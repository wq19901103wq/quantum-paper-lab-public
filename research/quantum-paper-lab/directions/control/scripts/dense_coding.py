"""Braunstein & Kimble (2000), PRA 61, 042302. Capacities in nats per use."""
import argparse
import csv
import json
from math import asinh, exp, expm1, log, log1p, pi, sinh, sqrt
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

from dense_baselines import coherent, squeezed, thermal
from dense_optics import information

# Printed values and half-units, in the order n, r, dB. Eq. (17) has exact n.
TARGETS = {"thermal": ((1.884, .7809, 6.78), (.0005, .00005, .005)),
           "squeezed": ((1., .5493, 4.77), (1e-9, .00005, .005))}


def optimum(n):
    """Spend only the photons in the displaced arm, including its squeezed vacuum."""
    upper = asinh(sqrt(n))

    def rate(r):
        return float(information(r, max(0., n - sinh(r)**2)))

    if not n:
        return rate(0.), 0.
    best = minimize_scalar(lambda r: -rate(r), method="bounded", bounds=(0., upper),
                           options={"xatol": 1e-12, "maxiter": 200})
    if not best.success:
        raise ArithmeticError(best.message)
    return max((rate(r), float(r)) for r in (0., best.x, upper))


def integral(r, sigma2):
    """Eq. (9) independently of the optics module, in four standard normals."""
    z, w = np.polynomial.hermite.hermgauss(5)
    x, p, u, v = np.meshgrid(z*sqrt(2), z*sqrt(2), z*sqrt(2), z*sqrt(2), indexing="ij")
    alpha = (x + 1j*p)*sqrt(sigma2/2)
    beta = alpha/sqrt(2) + (u + 1j*v)*exp(-r)/2
    conditional = (2*exp(2*r)/pi)*np.exp(-2*exp(2*r)*abs(beta-alpha/sqrt(2))**2)
    width = sigma2 + exp(-2*r)
    marginal = 2/(pi*width)*np.exp(-2*abs(beta)**2/width)
    weights = np.einsum("i,j,k,l->ijkl", w, w, w, w)/pi**2
    return float(np.sum(weights*np.log(conditional/marginal)))


def photon_entropy(n):
    """Sum entropy by binary digits of the geometric photon number at large n."""
    if not n:
        return 0.
    # P(bit j=1)/P(bit j=0) = (n/(1+n))**(2**j), independent of other bits.
    a, total = log1p(1/n), 0.
    while a < 50:
        odds = exp(-a)
        total += log1p(odds) + a*odds/(1+odds)
        a *= 2
    return total


def grid_point(n):
    dense, r = optimum(n)
    sq, sr = squeezed(n)
    row = dict(n=n, sigma2=n-sinh(r)**2)
    for name, value, paper in (
        ("dense", dense, log1p(n+n*n)), ("r", r, log1p(2*n)/2),
        ("thermal", thermal(n), log1p(n) + n*log1p(1/n) if n else 0.),
        ("coherent", coherent(n), log1p(n)), ("squeezed", sq, log1p(2*n)),
        ("squeezed_r", sr, log1p(2*n)/2),
    ):
        row[name] = float(value)
        row[name+"_paper"] = paper
        row[name+"_delta"] = float(value-paper)
    return row


def intersection(name):
    def gap(n):
        baseline = thermal(n) if name == "thermal" else squeezed(n)[0]
        return optimum(n)[0] - baseline

    n = brentq(gap, .1, 4., xtol=1e-13)
    capacity, r = optimum(n)
    paper, tolerances = TARGETS[name]
    values = {}
    for key, actual, ref, tol in zip(("n", "r", "dB"), (n, r, 20*r/log(10)), paper, tolerances):
        values[key] = dict(paper=ref, actual=actual, delta=actual-ref, tolerance=tol,
                           passed=abs(actual-ref) <= tol)
    return dict(values=values, capacity=capacity, gap=float(gap(n)),
                change_of_sign=bool(gap(n-1e-5) < 0 < gap(n+1e-5)),
                n_from_printed_r=expm1(2*paper[1])/2)


def large_squeezing():
    points = []
    for r in (2, 4, 6, 8):
        n = exp(r)*sinh(r)
        dense = float(information(r, n-sinh(r)**2))
        single = photon_entropy(n)
        points.append(dict(r=r, n=n, dense=dense, thermal=single, ratio=dense/single))
    last, prev = points[-1], points[-2]
    slopes = {k: (last[k]-prev[k])/(last["r"]-prev["r"]) for k in ("dense", "thermal")}
    closer = all(abs(b["ratio"]-2) < abs(a["ratio"]-2) for a, b in zip(points, points[1:]))
    return dict(points=points, slopes=slopes, closer_to_two=closer,
                passed=closer and abs(slopes["dense"]-4)<.001 and abs(slopes["thermal"]-2)<.001)


def evaluate():
    grid = [grid_point(i/20) for i in range(201)]
    errors = {key[:-6]: max(abs(row[key]) for row in grid)
              for key in grid[0] if key.endswith("_delta")}
    roots = {name: intersection(name) for name in TARGETS}
    order = {}
    for name, crossing in (("coherent", 0.), ("squeezed", 1.),
                           ("thermal", roots["thermal"]["values"]["n"]["actual"])):
        order[name] = all((row["dense"]-row[name])*(row["n"]-crossing)>0
                          if row["n"] not in (0., crossing) else abs(row["dense"]-row[name])<=1e-9
                          for row in grid)
    cases = []
    for r in (0., .5, 1.):
        for s in (.25, 1., 3.):
            paper = log1p(s*exp(2*r))
            cases.append(dict(r=r, sigma2=s, paper=paper, integral=integral(r, s),
                              optics=float(information(r, s)), paired=float(information(r, s, flip=True, swap=True)),
                              phase_only=float(information(r, s, flip=True)),
                              swap_only=float(information(r, s, swap=True))))
    for row in cases:
        row["delta"] = row["integral"] - row["paper"]
        wrong = log1p(row["sigma2"]*exp(-2*row["r"]))
        row["passed"] = (all(abs(row[k]-row["paper"])<=1e-9 for k in ("integral", "optics", "paired"))
                         and all(abs(row[k]-wrong)<=1e-9 for k in ("phase_only", "swap_only")))
    limits = large_squeezing()
    checks = dict(grid=all(v <= (1e-6 if k in ("r", "squeezed_r") else 1e-9)
                           for k, v in errors.items()), order=all(order.values()),
                  integral_and_phase=all(row["passed"] for row in cases), asymptotes=limits["passed"])
    for key, root in roots.items():
        checks[key] = (root["change_of_sign"] and abs(root["gap"]) <= 1e-9 and
                       all(v["passed"] for v in root["values"].values()))
    return grid, cases, dict(source="10.1103/PhysRevA.61.042302", unit="nat/use", points=len(grid),
                             max_abs_delta=errors, order=order, crossings=roots, asymptotes=limits,
                             max_abs_integral_delta=max(abs(x["delta"]) for x in cases),
                             checks=checks, paper_reproduced=all(checks.values()))


def plot(grid, roots, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    ns = np.array([row["n"] for row in grid])
    for key, label, color in (("dense", "Dense coding", "#122f56"),
                              ("thermal", "Photon counting", "#d25624"),
                              ("squeezed", "Squeezed homodyne", "#008879"),
                              ("coherent", "Coherent heterodyne", "#736096")):
        left.plot(ns, [row[key+"_paper"] for row in grid], color=color, label=label)
        left.scatter(ns[::10], [row[key] for row in grid[::10]], s=19, facecolor="white",
                     edgecolor=color, zorder=3)
        if key in roots:
            right.plot(ns, [row["dense"]-row[key] for row in grid], color=color, label="vs. "+label)
            n = roots[key]["values"]["n"]["actual"]
            right.scatter([n], [0], color=color, zorder=3)
            right.annotate(f"n = {n:.6f}", (n, 0), xytext=(-60, 40) if key == "squeezed" else (0, -44),
                           textcoords="offset points", color=color, arrowprops=dict(arrowstyle="-", color=color))
    right.axhline(0, color="0.4", lw=1, ls="--")
    left.set(title="Paper formulas (lines) and simulation (circles)", ylabel="Capacity (nats / use)", xlim=(0, 10))
    right.set(title="When does dense coding win?", ylabel="Capacity difference (nats / use)",
              xlim=(0, 3), ylim=(-.45, .67))
    for ax in (left, right):
        ax.set_xlabel("Mean photons in the signal mode")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.17)
        ax.legend(frameon=False, fontsize=9, loc="upper left")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="metrics.json path in a fresh directory")
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    grid, cases, metrics = evaluate()
    for name, rows in (("capacities.csv", grid), ("integrals.csv", cases)):
        with path.with_name(name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot(grid, metrics["crossings"], path.with_name("comparison.png"))
    path.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
