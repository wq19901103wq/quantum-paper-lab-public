"""Kimble et al. Fig. 4. Separate physical predictions from an EPS layer fit."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from qnd_optics import fig4_curve

SOURCE = Path(__file__).resolve().parents[1] / "results/qnd-source-20261216/source.csv"
DIGEST = "0aa03016d2fb2c41ef09cb15c75cf51e64d7be27e74e11456959fa81de30d57f"
ANCHORS = (0, 5, 17, 28, 116)
PRINTED = math.log(10)/2
IDENTITY = (0., 1., 0., 1.)
AXES = {"none": (), "x": (0, 1), "y": (2, 3), "xy": (0, 1, 2, 3)}


def fixed(log_x, params):
    """log x_plot=a+b log x, log y_plot=c+d log y. Unit power, Eq. (52)."""
    a, b, c, d, r = params
    u = (log_x-a)/b
    x2 = np.exp(2*u)
    k = 2/(x2*(1+x2))
    # Project on squeezed and anti-squeezed axes before adding the variances.
    var = (np.exp(-2*r)*(1+k)**2 + np.exp(2*r)*(1-k)**2)/(4*k)
    return c+d*(.5*np.log(var)-u)


def fit(u, v, axes="xy", r=None):
    p = np.array([*IDENTITY, PRINTED if r is None else r])
    ix = list(AXES[axes]) + ([4] if r is None else [])
    if not ix:
        return p
    low = np.array([-.5, .5, -.5, .5, .5])
    def residual(z):
        q = p.copy()
        q[ix] = z
        return fixed(u, q) - v
    opt = least_squares(residual, p[ix], bounds=(low[ix], low[ix]+1),
                        max_nfev=1000, ftol=1e-13, xtol=1e-13, gtol=1e-13)
    if not opt.success:
        raise ArithmeticError(opt.message)
    p[ix] = opt.x
    return p


def other(x, mode, params):
    a, b, c, d = params[:4]
    real_x = math.exp((math.log(x)-a)/b)
    y = 1/real_x if mode == "SQL" else fig4_curve(real_x, mode)
    return math.exp(c+d*math.log(y))


def bandwidth(r):
    s = math.exp(-2*r)
    q = (2-s+1/s)/(s+1/s)
    k = q+math.sqrt(q*q-1)
    def crossing(t):
        return math.sqrt((math.sqrt(1+8/t)-1)/2)
    lo, hi = crossing(k), crossing(1/k)
    return dict(low=lo, high=hi, width=hi-lo, center=math.exp(-r))


def slope_bounds(x, y, lines, r):
    """Eliminate the vertical offset from all pairs of log-error bands."""
    z = fixed(np.log(x), (*IDENTITY, r))
    v = np.log(y)
    width = math.log(1.03/.97)
    lo, hi = (0., []), (math.inf, [])
    for i in range(len(x)):
        for j in range(len(x)):
            if z[i] > z[j]:
                w = float(z[i]-z[j])
                pair = [lines[i], lines[j]]
                lo = max(lo, ((float(v[i]-v[j])-width)/w, pair))
                hi = min(hi, ((float(v[i]-v[j])+width)/w, pair))
    return dict(lower=lo, upper=hi, possible=lo[0] <= hi[0])


def score(errors):
    return dict(total=len(errors), passed=int(np.sum(abs(errors) <= .03)),
                max_relative=float(max(abs(errors))))


def analyze():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("unexpected EPS data")
    with SOURCE.open(encoding="utf-8") as f:
        raw = list(csv.DictReader(f))
    pts = [r for r in raw if r["curve"] == "fixed"]
    x, y, gw = [np.array([float(r[k]) for r in pts]) for k in ("x", "paper", "gwinc")]
    u, v = np.log(x), np.log(y)
    anchors = np.isin(np.arange(len(x)), ANCHORS)
    rows, stats, slopes = [], {}, {}
    for model, r in [("printed", PRINTED), ("R1", 1.)]:
        slopes[model] = slope_bounds(x, y, [int(t["eps_line"]) for t in pts], r)
        for axes in AXES:
            label = model+"_"+axes
            p = fit(u[anchors], v[anchors], axes, r)
            pred = np.exp(fixed(u, p))
            err = pred/y-1
            stats[label] = dict(parameters=p.tolist(), all=score(err),
                                remaining=score(err[~anchors]))
            if label == "printed_none":
                stats[label]["max_gwinc_relative"] = float(max(abs(pred/gw-1)))
            for i, pt in enumerate(pts):
                rows.append(dict(model=label, eps_line=int(pt["eps_line"]), x=x[i],
                                 anchor=bool(anchors[i]), paper=y[i], calculated=pred[i],
                                 delta=pred[i]-y[i], relative=err[i], passed=abs(err[i]) <= .03))
    params = stats["R1_xy"]["parameters"]
    cross = {}
    for mode in ("SQL", "conv", "si", "vo", "sv"):
        subset = [(float(t["x"]), float(t["paper"])) for t in raw if t["curve"] == mode]
        cross[mode] = {name: score(np.array([other(a, mode, p)/b-1 for a, b in subset]))
                       for name, p in (("original", IDENTITY), ("shared", params))}
    subsets = {"all": np.ones(len(x), dtype=bool), "five": anchors}
    subsets.update({f"stride_{j}": np.arange(len(x)) % 4 == j for j in range(4)})
    inferred = {}
    for name, use in subsets.items():
        p = fit(u[use], v[use])
        inferred[name] = dict(n=int(use.sum()), parameters=p.tolist(), s=math.exp(-2*p[-1]),
                              all=score(np.expm1(fixed(u, p)-v)))
    return dict(paper_reproduced=False, tolerance=.03, input_sha256=DIGEST,
                anchor_lines=[int(pts[i]["eps_line"]) for i in ANCHORS],
                comparisons=stats, vertical_bounds=slopes, inferred=inferred, control_curves=cross,
                physical=dict(printed=bandwidth(PRINTED), R1=bandwidth(1.))), rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    dest = parser.parse_args().output
    metrics, rows = analyze()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with dest.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
