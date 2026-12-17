"""Infer all peak-curve detunings within the fixed vertical image tolerance."""

import argparse
import csv
import json
import math
from pathlib import Path
from itertools import combinations

BASE = Path(__file__).resolve().parents[1]
TOL = 4.17899 / (2 * 5302.13)
REF = BASE / "results/birnbaum-zz-20261215/reference.csv"
STATES = BASE / "results/birnbaum-grid-20261217/peaks.csv"


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def intervals(curve, target, tol=TOL):
    """All closed x intervals where a piecewise linear curve is in target band."""
    out = []
    lo, hi = target - tol, target + tol
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if max(y0, y1) < lo or min(y0, y1) > hi:
            continue
        if y0 == y1:
            a, b = (x0, x1) if lo <= y0 <= hi else (x0, x0)
        else:
            xa = x0 + (lo - y0) * (x1 - x0) / (y1 - y0)
            xb = x0 + (hi - y0) * (x1 - x0) / (y1 - y0)
            a, b = max(x0, min(xa, xb)), min(x1, max(xa, xb))
        if a <= b + 1e-14:
            out.append([a, b])
    merged = []
    for a, b in sorted(out):
        if merged and a <= merged[-1][1] + 1e-12:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def b_union(point, a):
    x, branches = point
    return [(lo - a * x, hi - a * x) for lo, hi in branches]


def feasible(points, a):
    """Intersect union intervals in b; return a concrete witness if feasible."""
    choices = [(-math.inf, math.inf)]
    for p in points:
        next_choices = []
        for left, right in choices:
            for lo, hi in b_union(p, a):
                l, r = max(left, lo), min(right, hi)
                if l <= r + 1e-12:
                    next_choices.append((l, r))
        choices = next_choices
        if not choices:
            return None
        choices = merge(choices)
    return choices[0]


def merge(intervals_):
    out = []
    for l, r in sorted(intervals_):
        if out and l <= out[-1][1] + 1e-12:
            out[-1][1] = max(out[-1][1], r)
        else:
            out.append([l, r])
    return out


def solve(points, mode):
    if mode == "offset":
        return feasible(points, 1.0)
    if mode == "scale":
        # b=0: each point independently constrains a; intersect all unions.
        ranges = [(0.0, math.inf)]
        for x, branches in points:
            new = []
            for l, r in ranges:
                for u, v in branches:
                    if x > 0:
                        z = (u / x, v / x)
                    elif x < 0:
                        z = (v / x, u / x)
                    elif u <= 0 <= v:
                        z = (0, math.inf)
                    else:
                        continue
                    q, w = max(l, z[0]), min(r, z[1])
                    if q <= w + 1e-12:
                        new.append((q, w))
            ranges = merge(new)
            if not ranges:
                return None
        return next(((max(1e-12, l), r) for l, r in ranges if r > 0), None)
    # The finite support of every mapped vertex bounds a. Boundary crossings
    # of b-interval endpoints partition a into cells of constant feasibility.
    xmin, xmax = min(x for x, _ in points), max(x for x, _ in points)
    support_lo = min((lo for _, br in points for lo, hi in br), default=0.0)
    support_hi = max((hi for _, br in points for lo, hi in br), default=0.0)
    if xmin == xmax:
        band = feasible(points, 1.0)
        return {"a": 1.0, "b": sum(band) / 2} if band else None
    if support_lo >= support_hi:
        return None
    amin = 0.0

    # Any two mapped x values lie in [support_lo,support_hi], so a cannot
    # exceed support_width / the distance between the outermost vertices.
    amax = max(amin * 2, (support_hi - support_lo) / (xmax - xmin) + 1e-8)
    lines = []
    for x, br in points:
        for lo, hi in br:
            lines.extend(((-x, lo), (-x, hi)))
    events = {amin, amax}
    for i, (m, c) in enumerate(lines):
        for n, d in lines[:i]:
            if abs(m - n) > 1e-15:
                a = (d - c) / (m - n)
                if amin < a < amax:
                    events.add(a)
    ordered = sorted(events)
    probes = ordered + [(l + r) / 2 for l, r in zip(ordered, ordered[1:])]
    for a in sorted(probes):
        if a <= 0:
            continue
        witness = feasible(points, a)
        if witness is not None:
            return {"a": a, "b": sum(witness) / 2}
    return None


def calculate():
    refs = [
        r
        for r in read(REF)
        if r["quantity"] == "T" and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    if len(refs) != 72:
        raise ValueError(f"expected 72 fixed vertices, got {len(refs)}")
    states = read(STATES)
    curves = {
        "left": sorted(
            (float(r["x"]), float(r["n4_transmission"]))
            for r in states
            if -0.1 >= float(r["x"]) >= -1.1
        ),
        "right": sorted(
            (float(r["x"]), float(r["n4_transmission"]))
            for r in states
            if 0.1 <= float(r["x"]) <= 1.1
        ),
    }
    allpts = []
    rows = []
    for r in refs:
        x, y = float(r["x"]), float(r["paper"])
        side = "left" if x < 0 else "right"
        br = intervals(curves[side], y)
        allpts.append((x, br))
        rows.append(
            {
                "index": r["index"],
                "side": side,
                "x": x,
                "paper_T": y,
                "interval_count": len(br),
                "intervals_json": json.dumps(br, separators=(",", ":")),
            }
        )
    byside = {
        s: [p for p in allpts if ("left" if p[0] < 0 else "right") == s] for s in curves
    }
    result = {
        "figure": "Nature 436 (2005) Supplement Fig. 1 black zz T",
        "vertices": len(refs),
        "vertical_tolerance_T": TOL,
        "curve_support": {s: [c[0][0], c[-1][0]] for s, c in curves.items()},
        "interval_counts": {
            "total": sum(len(p[1]) for p in allpts),
            "multi_branch": sum(len(p[1]) > 1 for p in allpts),
            "no_branch": sum(not p[1] for p in allpts),
        },
        "whole": {
            "affine": solve(allpts, "affine"),
            "offset_a1": solve(allpts, "offset"),
            "scale_b0": solve(allpts, "scale"),
        },
        "by_peak": {
            s: {
                "vertices": len(ps),
                "affine": solve(ps, "affine"),
                "offset_a1": solve(ps, "offset"),
                "scale_b0": solve(ps, "scale"),
            }
            for s, ps in byside.items()
        },
        "interpretation": "diagnostic only; original whole-figure counts remain T 317/344 and log10_g2 386/386; no whole-paper reproduction claim",
    }
    for side in byside:
        selected = [(r["index"], p) for r, p in zip(rows, allpts) if r["side"] == side]
        for size in (2, 3, 4):
            bad = next(
                (
                    [i for i, p in group]
                    for group in combinations(selected, size)
                    if solve([p for _, p in group], "affine") is None
                ),
                None,
            )
            if bad:
                result["by_peak"][side]["conflicting_vertex_indices"] = bad
                break
    return result, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    metrics, rows = calculate()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with a.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
