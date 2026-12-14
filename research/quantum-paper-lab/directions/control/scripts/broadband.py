"""Broadband teleportation, PRA 62, 022309, Figs. 5–7 and Eqs. (62)–(78)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tarfile

from scipy.optimize import brentq

from opo_spectrum import comparison, quadratures, write_table

SOURCE = "b1c5672efe1c147ce8d318fcb4d6f9642b0706a6da3e4971e3de99d66e7a662c"
REFERENCE = Path(__file__).resolve().parents[1]/"results/broadband-20261214/reference.csv"
PUMPS = (.1, .2, .4, .6, 1.)
WIDTH = {5: (5.8, 8.6, 12.4, 15.2, 19.6), 6: (1.2, 2.6, 4.2, 5.2, 6.8)}
PEAK = {5: (.6, .69, .84, .94, 1.), 6: (.52, .57, .74, .89, 1.)}
X0, X1 = 58.1023, 391.537
Y0, Y1 = 77.5353, 353.031
YSCALE = .6/(Y1-Y0)


def extract(path):
    """Read only the three named EPS members, without executing PostScript."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Expected the quant-ph/9902030v2 source archive")
    rows = []
    with tarfile.open(path, "r:gz") as archive:
        for fig in (5, 6, 7):
            eps = archive.extractfile(f"fig{fig}.eps").read().decode("latin1")
            ticks = ("58.1023 72.9454 m", "391.537 72.9454 m",
                     "49.7663 77.5353 m", "49.7663 353.031 m")
            labels = tuple(map(float, re.findall(r"\(e=([\d.]+)\) show", eps)))
            if not all(t in eps for t in ticks) or labels != PUMPS:
                raise ValueError("Unexpected axis ticks or pump labels")
            # The dashed classical line precedes the five solid curves.
            paths = eps.split("0.5 w\n")[-1].split("0.350107 w\n")
            for i, body in enumerate(paths):
                if i > 1:
                    raise ValueError("Unexpected linewidth change")
                curves = []
                for segment in body.split("\nS\n")[:-1]:
                    xy = [(float(x), float(y)) for x, y in
                          re.findall(r"^([\d.]+) ([\d.]+) [mL]$", segment, re.M)]
                    if xy[0][0] == X0:
                        curves.append(xy)
                    elif xy[0] == curves[-1][-1]:
                        curves[-1].extend(xy[1:])
                    else:
                        raise ValueError("Discontinuous EPS path")
                pumps = labels if i else (0.,)
                for pump, points in zip(pumps, curves, strict=True):
                    if points[-1][0] != X1 or any(a[0] >= b[0] for a, b in zip(points, points[1:])):
                        raise ValueError("Incomplete or unordered curve")
                    rows.extend(dict(figure=fig, epsilon=pump, x=x, y=y,
                                     linewidth=.350107 if i else .5) for x, y in points)
    return rows


def archived():
    expected = "e2daa4957a05e408cd9924de1883e600b6f32f380169210b83367c1ab3167ac6"
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected reference table, check against the source archive")
    with REFERENCE.open() as stream:
        return [dict(figure=int(row.pop("figure")), **{k: float(v) for k, v in row.items()})
                for row in csv.DictReader(stream)]


def simulate(fig, e, w):
    """Return F and the closed-form errors for fidelity, variance and swap gain."""
    from broadband_direct import direct
    from broadband_swap import optimum

    a, b = (1+e)**2+w*w, (1-e)**2+w*w
    if fig == 6:
        gain, f = optimum(e, w)
        return f, f-1/(1+2*a*b/(a*a+b*b)), 0., gain-(a*a-b*b)/(a*a+b*b)
    beta, eta2 = (.9, .97) if fig == 7 else (1., 1.)
    vx, vp, f = direct(e, w, beta, eta2)
    # Cross-check with the OPO spectrum also used in the Takeno calculation.
    noise = quadratures(e, beta, abs(w))[0] if w else 1-4*e*beta/a
    v = 2*(noise+(1-eta2)/eta2)
    return f, f-1/(2-4*e*beta/a+(1-eta2)/eta2), max(abs(vx-v), abs(vp-v)), 0.


def compare_figures(points):
    rows, summary = [], {}
    for p in points:
        fig, e = p["figure"], p["epsilon"]
        w = 12*(p["x"]-X0)/(X1-X0)-6
        paper = .4+(p["y"]-Y0)*YSCALE
        if e:
            value, df, dv, dg = simulate(fig, e, w)
        else:
            # The dashed line in Fig. 7 is the ideal classical benchmark.
            value, df, dv, dg = simulate(6 if fig == 6 else 5, 0., w)
        row = comparison(fig, "quantum" if e else "classical", w, paper, value,
                         YSCALE*p["linewidth"]/2, epsilon=e, formula_delta=df,
                         max_variance_error=dv, gain_delta=dg)
        rows.append(row)
        key = f"fig{fig}" + ("" if e else "_classical")
        stats = summary.setdefault(key, dict(points=0, passed=0, max_abs_delta=0.))
        stats["points"] += 1
        stats["passed"] += int(row["within"])
        stats["max_abs_delta"] = max(stats["max_abs_delta"], abs(row["delta"]))
    return rows, summary


def compare_text():
    from broadband_direct import direct

    rows = []
    for fig in (5, 6):
        for i, e in enumerate(PUMPS):
            peak = simulate(fig, e, 0.)[0]
            w = brentq(lambda x: simulate(fig, e, x)[0]-.51, 0., 16., xtol=1e-13)
            tol = 1e-9 if e == 1 else (.05 if fig == 5 and i == 0 else .005)
            rows.append(comparison(fig, "peak", e, PEAK[fig][i], peak, tol))
            rows.append(comparison(fig, "bandwidth", e, WIDTH[fig][i], 2*w, .05))
    vx, vp, f = direct(.77, .56, .9, .97)
    for name, ref, actual, tol in (("Vx", .453, vx, .0005), ("Vp", .453, vp, .0005),
                                    ("F", .815, f, .0005), ("omega", .56, 1.1*2*180/790, .005)):
        rows.append(comparison(78, name, .77, ref, actual, tol))
    return rows


def grid_diagnostic():
    """Post hoc check only. The article does not specify a frequency step."""
    rows = []
    for fig in (5, 6):
        for e, paper in zip(PUMPS, WIDTH[fig], strict=True):
            # Walk out from zero until the first failed sample. Do not seed
            # the scan with the published width or truncate it at the axis.
            for j in range(1, 161):
                f = simulate(fig, e, j/10)[0]
                if f < .51:
                    width = (j-1)/5
                    rows.append(dict(figure=fig, epsilon=e, paper=paper, width=width,
                                     delta=width-paper, last_f=simulate(fig, e, (j-1)/10)[0],
                                     next_f=f))
                    break
            else:
                raise ArithmeticError("No threshold crossing")
    return rows


def evaluate(points):
    curves, figures = compare_figures(points)
    body = compare_text()
    errors = {k: max(abs(r[k]) for r in curves)
              for k in ("formula_delta", "max_variance_error", "gain_delta")}
    direct, swap = [[r["calculated"] for r in body
                     if r["series"] == fig and r["model"] == "bandwidth"] for fig in (5, 6)]
    checks = dict(figures=all(r["within"] for r in curves),
                  equations=all(v <= (1e-6 if k == "gain_delta" else 1e-9) for k, v in errors.items()),
                  narrower=all(a > b for a, b in zip(direct, swap, strict=True)))
    for key in ("bandwidth", "peak", "Vx", "Vp", "F", "omega"):
        checks[key] = all(r["within"] for r in body if r["model"] == key)
    return curves, body, dict(source="10.1103/PhysRevA.62.022309", source_archive_sha256=SOURCE,
                              figures=figures, max_errors=errors, checks=checks,
                              text_passed=sum(r["within"] for r in body), text_count=len(body),
                              paper_reproduced=all(checks.values()))


def plot(curves, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.15), sharey=True, layout="constrained")
    colors = ("#28618e", "#028579", "#934b87", "#c35624", "#1a304f")
    for num, ax, label in zip((5, 6, 7), axes, ("Direct", "After swapping", "With losses")):
        freq = [i/50 for i in range(-300, 301)]
        for e, color in zip(PUMPS, colors):
            group = [r for r in curves if r["series"] == num and r["epsilon"] == e]
            ax.plot(freq, [simulate(num, e, w)[0] for w in freq], color=color, label=f"{e:g}")
            ax.scatter([r["x"] for r in group], [r["paper"] for r in group], edgecolor=color,
                       facecolor="white", s=9, lw=.7, zorder=3)
        ax.set(title=f"Fig. {num}   {label}", xlabel="Normalized frequency ω",
               xlim=(-6.15, 6.15), ylim=(.4, 1.02))
        ax.axhline(.5, color=".35", lw=.9, ls="--")
        ax.grid(alpha=.15)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Coherent-state fidelity")
    axes[1].legend(title="Pump ε", frameon=False, loc="upper right", fontsize=8)
    fig.suptitle("Broadband teleportation    /    Paper vertices (circles) and simulation (lines)")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="quant-ph/9902030v2 source tar.gz")
    args = parser.parse_args()
    points = extract(args.source) if args.source else archived()
    curves, body, metrics = evaluate(points)
    root = args.output.parent
    grid = grid_diagnostic()
    metrics["diagnostic_only"] = dict(step=.1, grid_matches=sum(r["delta"] == 0 for r in grid),
                                      grid_count=len(grid))
    if args.source:
        write_table(root/"reference.csv", points)
    write_table(root/"curves.csv", curves)
    write_table(root/"text.csv", body)
    write_table(root/"grid.csv", grid)
    plot(curves, root/"comparison.png")
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
