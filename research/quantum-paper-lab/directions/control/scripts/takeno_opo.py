#!/usr/bin/env python3
"""Takeno et al. quant-ph/0702139v1: phase mixing and optimum OPO pump."""
import argparse
import csv
import math
from pathlib import Path

from scipy.optimize import brentq, minimize_scalar

from opo_spectrum import checked, comparison, quadratures, save, write_table

REFERENCE = Path(__file__).resolve().parents[1] / "results/takeno-opo-20261214/vertices.csv"
DIGEST = "d1f43e4e63f7df248ee22c7dbce87a5138058631571d3577efae0e021867dda3"
PUMP = "7dd6572c429b8444dc5a0676785eb83248ebd61d0c28c38c2b4f31ee54318b5a"
LEVELS = "7c11bd75fcfbf8a2d64096c7980e9d7fc5aef2b25dfcfa7c40e2371c9cde57f5"
CIRCUIT = 10**(-21.7/10)
DB_UNIT = 32/(1968-275)
LOSS_UNIT = .01/(165.445-2.70557)
BOUNDARIES = (7932, 8736, 9540, 10344, 11147, 11951, 12755, 13559, 14363, 15167,
              15971, 16775, 17579, 18383, 19187, 19991, 20794, 21567, 22322, 23055,
              23768, 24457, 25122, 25761, 26372, 26955, 27487, 27907, 28207, 28375)


def extract(folder):
    rows = []

    def add(name, line, x, y):
        rows.append(dict(series=name, line=line, eps_x=x, eps_y=y))

    lines = checked(folder / "ppd3.eps", PUMP)
    for series, first, last in (("1.5_s", 1535, 1635), ("1.5_a", 1644, 1744),
                                ("3.9_s", 1752, 2072), ("3.9_a", 2079, 2399)):
        seen = set()
        for i in range(first, last+1):
            parts = lines[i-1].split()
            if len(parts) == 3 and parts[-1] in ("m", "l"):
                point = tuple(map(float, parts[:2]))
                if point not in seen:
                    add(series, i, *point)
                    seen.add(point)
    for i in range(2406, 2451):
        parts = lines[i-1].split()
        if parts[:1] == ["2312"] and parts[2:] == ["28", "28", "rectfill"]:
            y = float(parts[1])+14
            add("100_s" if y > 1439 else "100_a", i, 2326., y)

    lines = checked(folder / "levels8.eps", LEVELS)
    for j, start in enumerate(BOUNDARIES):
        # The first arm of each filled path is the contour. The rest closes the box.
        for i in range(start, start+804):
            x, y, op = lines[i-1].split()
            if op not in ("mo", "li"):
                raise ValueError("unexpected level path")
            add(f"level_{-13+j/4:.2f}", i, float(x), float(y))
            if float(x) >= 221.844 or float(y) >= 165.445:
                break
        else:
            raise ValueError("unclosed level path")
    for i in range(30147, 30348):
        x, y, _ = lines[i-1].split()
        add("ridge", i, float(x), float(y))
    return rows


def efficiency(loss):
    return .998*.988**2*.99*.123/(.123+loss)


def fitted_loss(x):
    return .00249+.00222*x


def frequency(loss, angular):
    gamma = 299792458*(.123+loss)/.5
    return 2e6/gamma * (2*math.pi if angular else 1)


def db(value):
    return 10*math.log10(value)


def spectrum(x, theta, loss, angular=False, noise=CIRCUIT):
    """Squeezed, antisqueezed in dB, theta in degrees."""
    s, a = quadratures(x, efficiency(loss), frequency(loss, angular))
    leak = (a-s)*math.sin(math.radians(theta))**2
    return tuple(db((v+noise)/(1+noise)) for v in (s+leak, a-leak))


def optimal_x(theta, loss, angular=False):
    """At fixed loss, the minimum is at D_anti/D_squeezed = tan(|theta|) or x=1."""
    t = math.tan(math.radians(abs(theta)))
    if t >= 1 or abs(theta) >= 45:
        raise ValueError("expected small phase noise in degrees")
    b = frequency(loss, angular)
    k = (1+t)/(1-t)
    # Smaller root of x^2 - 2 k x + (1+b^2) = 0, if below threshold.
    return min(1., k-math.sqrt(max(0., k*k-1-b*b)))


def ridge(theta, angular):
    return brentq(lambda loss: fitted_loss(optimal_x(theta, loss, angular))-loss, 0, .01)


def pump_optimum(theta, angular):
    def objective(x):
        return spectrum(x, theta, fitted_loss(x), angular)[0]
    result = minimize_scalar(objective, bounds=(0, 1), method="bounded",
                             options={"xatol": 1e-12})
    if not result.success:
        raise ValueError("pump optimization failed")
    x = min((0., float(result.x), 1.), key=objective)
    return dict(x=x, db=objective(x), delta_from_approx_082=x-.82 if theta == 1.5 else None)


def offline():
    s, a = [(1+CIRCUIT)*10**(v/10)-CIRCUIT for v in (-9.01, 15.12)]
    q = math.sin(math.radians(1.5))**2
    shift = (a-s)*q/(1-2*q)
    u, v = 1-(s-shift), a+shift-1
    rows = []
    for name, ref, value, error, digits in [
            ("circuit_s", -9.22, db(s), .15, 2), ("circuit_a", 15.15, db(a), .14, 2),
            ("unmixed_s", -10.12, db(s-shift), .18, 2),
            ("unmixed_a", 15.15, db(a+shift), .14, 2),
            ("inferred_loss", .0709, 1-u*v/(v-u), .0045, 4),
            ("component_loss", .0645, 1-efficiency(.0038), None, 4)]:
        rows.append(comparison(name, "offline", 100, ref, value, .5*10**-digits,
                               uncertainty=error, within_uncertainty=(
                                   abs(ref-value) <= error if error is not None else None)))
    return rows


def compare(vertices):
    rows = []
    for vertex in vertices:
        name = vertex["series"]
        px, py = float(vertex["eps_x"]), float(vertex["eps_y"])
        for angular, model in ((False, "printed"), (True, "angular")):
            if name.startswith(("ridge", "level_")):
                theta = (px-35.812)*5/(221.844-35.812)
                loss = (165.445-py)*LOSS_UNIT
                if name == "ridge":
                    value = ridge(theta, angular)
                    rows.append(comparison("ridge" if theta >= 0 else "ridge_outside",
                                           model, theta, loss, value, .336*LOSS_UNIT,
                                           loss=loss, pump=optimal_x(theta, value, angular)))
                else:
                    x = optimal_x(theta, loss, angular)
                    value = spectrum(x, theta, loss, angular)[0]
                    rows.append(comparison(name, model, theta, float(name[6:]), value,
                                           .125, loss=loss, pump=x))
            else:
                square = name.startswith("100_")
                x = math.sqrt(100/180) if square else (px-606)/(2914-606)
                loss = .0038 if square else fitted_loss(x)
                theta = 1.5 if square else float(name.split("_")[0])
                paper = -10+(1968-py)*DB_UNIT
                for suffix, noise in (("", CIRCUIT), ("_no_circuit", 0.)):
                    value = spectrum(x, theta, loss, angular, noise)[int(name.endswith("_a"))]
                    rows.append(comparison(name, model+suffix, x, paper, value,
                                           DB_UNIT*(14 if square else 2.5), loss=loss, pump=x))
    return rows


def details():
    values = {}
    for angular, model in ((False, "printed"), (True, "angular")):
        points = []
        for angle, bound in ((1.5, -9), (0., -10)):
            x = optimal_x(angle, .0038, angular)
            y = spectrum(x, angle, .0038, angular)[0]
            points.append(dict(theta=angle, loss=.0038, x=x, db=y, upper_bound=bound,
                               below=y < bound))
        values[model] = dict(fixed_loss=points, varying_loss={
            str(a): pump_optimum(a, angular) for a in (1.5, 3.9)})
    return values


def diagnostics(rows):
    for r in list(rows):
        if r["model"] not in ("printed", "angular"):
            continue
        angular = r["model"] == "angular"
        if r["series"] == "ridge":
            x = pump_optimum(r["x"], angular)["x"]
            value = fitted_loss(x)
            suffix = "_varying_loss"
        elif r["series"].startswith("100_"):
            x = 1 - 1/math.sqrt(18.7)
            value = spectrum(x, 1.5, r["loss"], angular)[int(r["series"].endswith("_a"))]
            suffix = "_gain"
        else:
            continue
        rows.append(comparison(r["series"], r["model"]+suffix, r["x"], r["paper"],
                               value, r["tolerance"], loss=r["loss"], pump=x))


def intersection(*ranges):
    if None in ranges:
        return None
    lo, hi = max(r[0] for r in ranges), min(r[1] for r in ranges)
    return [lo, hi] if lo <= hi else None


def figure3_angles(points):
    """Invert both noise bands in sin²(theta) at the original pump coordinates."""
    if not points:
        raise ValueError("missing Figure 3 curves")
    interval = [0., .5]  # 0 to 45 degrees
    for r in points:
        loss = r["loss"]
        s, a = quadratures(r["x"], efficiency(loss), frequency(loss, True))
        if s == a:  # zero pump
            if abs(db((s+CIRCUIT)/(1+CIRCUIT))-r["paper"]) > r["tolerance"]:
                return None
            continue
        base, other = (s, a) if r["series"].endswith("_s") else (a, s)
        bounds = []
        for sign in (-1, 1):
            level = r["paper"] + sign*r["tolerance"]
            variance = (1+CIRCUIT)*10**(level/10) - CIRCUIT
            bounds.append((variance-base)/(other-base))
        interval = intersection(interval, sorted(bounds))
        if interval is None:
            return None
    return [math.degrees(math.asin(math.sqrt(q))) for q in interval]


def lossless_diagnostic(limit, rows):
    """Post-hoc alternatives only. Keep the printed-angle calculation unchanged."""
    angle, ref, tol = limit["x"], limit["paper"], limit["tolerance"]
    t = math.radians(angle)
    approx = comparison("lossless", "small_angle", angle, ref, db(2*t), tol)
    numeric = {}
    for model, c, s, result in (("ideal", math.cos(t), math.sin(t), limit),
                                ("small_angle", 1., t, approx)):
        fit = minimize_scalar(lambda v: c*c*v+s*s/v, bounds=(0., 1.),
                              method="bounded", options={"xatol": 1e-14})
        if not fit.success:
            raise ValueError("lossless optimization failed")
        value = db(fit.fun)
        numeric[model] = dict(variance=float(fit.x), minimum_db=value,
                              delta_from_formula_db=value-result["calculated"])

    printed = [angle-.05, angle+.05]
    text = [math.degrees(math.asin(10**((ref+sign*tol)/10)))/2 for sign in (-1, 1)]
    points = [r for r in rows if r["model"] == "angular"
              and r["series"] in (f"{angle}_s", f"{angle}_a")]
    figure = figure3_angles(points)
    return dict(small_angle=approx, numerical_minima=numeric, figure3_points=len(points),
                printed_deg=printed, text_deg=text, figure3_deg=figure,
                shared_deg=intersection(printed, text, figure))


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), layout="constrained")
    for j, phase in enumerate(("1.5", "3.9")):
        ax = axes[0, j]
        for sign in ("s", "a"):
            for model, color, style in (("printed", "#c15023", "--"), ("angular", "#167779", "-")):
                data = [r for r in rows if r["series"] == phase+"_"+sign and r["model"] == model]
                x = [r["x"] for r in data]
                label = "f / γ" if model == "printed" else "2πf / γ"
                ax.plot(x, [r["calculated"] for r in data], style, color=color,
                        label=label if sign == "s" else None)
            ax.scatter(x, [r["paper"] for r in data], s=9, lw=.55, edgecolors="black",
                       facecolors="none", label="Paper" if sign == "s" else None, zorder=3)
        ax.set(title="Fig. 3    Phase noise "+phase+"°", ylabel="Noise (dB)", xlabel="Normalized pump x")
        ax.legend(frameon=False)
    ax = axes[1, 0]
    phases = np.linspace(0, 5, 240)
    losses = np.linspace(0, .01, 150)
    z = [[spectrum(optimal_x(t, l, True), t, l, True)[0] for t in phases] for l in losses]
    field = ax.contourf(phases, losses, z, levels=np.arange(-13.25, -5.24, .25),
                        cmap="viridis", extend="both")
    fig.colorbar(field, ax=ax, label="Minimum (dB)")
    points = [r for r in rows if r["series"].startswith("level_") and r["model"] == "angular"]
    ax.scatter([r["x"] for r in points], [r["loss"] for r in points], s=.3, color="white")
    ax.scatter([1.5], [.0038], color="orange", marker="*", s=90)
    ax.set(title="Fig. 4    2πf / γ with paper contours (white)", ylabel="Loss L", xlabel="Phase noise (°)")
    ax = axes[1, 1]
    for model, style, label in (("printed", "--", "Fixed L, f / γ"), ("angular", "-", "Fixed L, 2πf / γ"),
                                ("angular_varying_loss", ":", "Varying L, 2πf / γ")):
        data = [r for r in rows if r["series"] == "ridge" and r["model"] == model]
        ax.plot([r["x"] for r in data], [r["delta"]*1e6 for r in data], style, label=label)
    tol = .336*LOSS_UNIT*1e6
    ax.axhspan(-tol, tol, color="grey", alpha=.2, label="Half line width")
    ax.set(title="Fig. 4    Black curve", ylabel="Loss difference (ppm)", xlabel="Phase noise (°)")
    ax.legend(frameon=False, fontsize=8)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="unpacked arXiv v1 source")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.source:
        vertices = extract(args.source)
        write_table(args.output.with_name("vertices.csv"), vertices)
    else:
        vertices = list(csv.DictReader(checked(REFERENCE, DIGEST)))
    rows = compare(vertices)
    diagnostics(rows)
    trace = [r for r in rows if r["series"] == "1.5_s" and r["model"] == "printed"]
    minimum = min(r["paper"] for r in trace)
    limits = [comparison("lossless", "ideal", a, ref, db(math.sin(2*math.radians(a))), .005)
              for a, ref in ((3.9, -8.66), (1.5, -12.81))]
    save(args.output, rows, source="quant-ph/0702139v1", primary="printed", offline=offline(),
         optima=details(), ideal_limits=limits, figure3_minimum_db=minimum,
         lossless_diagnostics=[lossless_diagnostic(limit, rows) for limit in limits],
         figure3_minimum_x=[r["x"] for r in trace if r["paper"] == minimum])
    plot(rows, args.output.with_name("opo.png"))


if __name__ == "__main__":
    main()
