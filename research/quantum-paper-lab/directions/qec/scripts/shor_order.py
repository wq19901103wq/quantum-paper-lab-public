#!/usr/bin/env python3
"""Find visible Shor–Smolin Fig. 3 yield crossings and compare digitized strokes."""

import argparse
import csv
import json
import math
from pathlib import Path

from cat_capacity import single_rate
from shor_smolin_figure import ARCHIVE

F_LO, F_HI = 0.8095, 0.8150
Y_LO, Y_HI = 1e-6, 1e-1
PIX_X = (572.0, 2033.0)
PIX_Y = (601.0, 2345.0)
HALF_WIDTH = 2.0
SCAN_STEPS = 20000
ROOT_TOL = 1e-10


def x_to_f(x):
    return F_LO + (x - PIX_X[0]) * (F_HI - F_LO) / (PIX_X[1] - PIX_X[0])


def f_to_x(f):
    return PIX_X[0] + (f - F_LO) * (PIX_X[1] - PIX_X[0]) / (F_HI - F_LO)


def y_to_rate(y):
    return 10 ** (-1 - (y - PIX_Y[0]) * 5 / (PIX_Y[1] - PIX_Y[0]))


def rate_to_y(rate):
    return PIX_Y[0] + (-1 - math.log10(rate)) * (PIX_Y[1] - PIX_Y[0]) / 5


def bisection(fn, lo, hi):
    flo, fhi = fn(lo), fn(hi)
    if flo == 0:
        return lo
    if fhi == 0:
        return hi
    if flo * fhi > 0:
        raise ValueError("root is not bracketed")
    while hi - lo > ROOT_TOL:
        mid = (lo + hi) / 2
        fm = fn(mid)
        if fm == 0:
            return mid
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def find_crossings(fs, curves):
    out = []
    for a in range(1, 8):
        for b in range(a + 1, 8):
            diffs = [curves[a][i] - curves[b][i] for i in range(len(fs))]
            for i in range(SCAN_STEPS):
                if diffs[i] * diffs[i + 1] > 0:
                    continue
                root = bisection(
                    lambda f: single_rate(a, f) - single_rate(b, f), fs[i], fs[i + 1]
                )
                ra, rb = single_rate(a, root), single_rate(b, root)
                if not (Y_LO <= ra <= Y_HI and Y_LO <= rb <= Y_HI):
                    continue
                if out and any(
                    r["k_a"] == a
                    and r["k_b"] == b
                    and abs(r["f"] - root) < ROOT_TOL * 2
                    for r in out
                ):
                    continue
                out.append(
                    dict(
                        k_a=a,
                        k_b=b,
                        f=root,
                        yield_rate=(ra + rb) / 2,
                        x=f_to_x(root),
                        analytic=True,
                        method="scan bracket + bisection",
                    )
                )
    return sorted(out, key=lambda r: (r["f"], r["k_a"], r["k_b"]))


def top_switches(fs, curves):
    top = []
    for i in range(len(fs)):
        vals = [(curves[k][i], k) for k in curves]
        visible = [(v, k) for v, k in vals if Y_LO <= v <= Y_HI]
        top.append(max(visible)[1] if visible else None)
    roots = []
    for i in range(SCAN_STEPS):
        if top[i] is None or top[i + 1] is None or top[i] == top[i + 1]:
            continue
        a, b = top[i], top[i + 1]
        root = bisection(
            lambda f: single_rate(a, f) - single_rate(b, f), fs[i], fs[i + 1]
        )
        rate = single_rate(a, root)
        if Y_LO <= rate <= Y_HI:
            roots.append(
                dict(
                    f=root,
                    x=f_to_x(root),
                    yield_rate=rate,
                    k_left=a,
                    k_right=b,
                    method="upper-envelope scan + bisection",
                )
            )
    return roots


def digitized():
    with ARCHIVE.open(newline="") as stream:
        rows = [
            (int(r["k"]), float(r["x"]), float(r["y"])) for r in csv.DictReader(stream)
        ]
    # Existing archive retains solid vertices and dashed-stroke centers, but
    # not the individual EPS path boundaries. Never join dashed centers.
    by = {k: [] for k in range(1, 8)}
    for k, x, y in rows:
        by[k].append((x, y))
    segments = {k: list(zip(by[k], by[k][1:])) if k % 2 else [] for k in by}
    out = []
    for a in range(1, 8):
        for b in range(a + 1, 8):
            if a % 2 == 0 or b % 2 == 0:
                continue
            for p0, p1 in segments[a]:
                for q0, q1 in segments[b]:
                    lo = max(p0[0], q0[0], PIX_X[0])
                    hi = min(p1[0], q1[0], PIX_X[1])
                    if hi < lo:
                        continue

                    def yy(p, q, x):
                        if q[0] == p[0]:
                            return (p[1] + q[1]) / 2
                        return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])

                    d0 = yy(p0, p1, lo) - yy(q0, q1, lo)
                    d1 = yy(p0, p1, hi) - yy(q0, q1, hi)
                    if d0 * d1 > 0:
                        continue
                    xp = (
                        lo
                        if d0 == 0
                        else (hi if d1 == 0 else lo + (hi - lo) * (-d0) / (d1 - d0))
                    )
                    yp = yy(p0, p1, xp)
                    if PIX_Y[0] <= yp <= PIX_Y[1]:
                        out.append(
                            dict(
                                k_a=a,
                                k_b=b,
                                x=xp,
                                f=x_to_f(xp),
                                y=yp,
                                half_width=HALF_WIDTH,
                                confidence="ambiguous within combined stroke widths",
                            )
                        )
    # At shared x grid positions, report whether the depicted stroke ordering
    # can be resolved. The source archive's dashed entries are isolated centers.
    orders = []
    xs = sorted(set(x for _, x, _ in rows))

    def band(k, x):
        ys = [y for xx, y in by[k] if xx == x]
        for p, q in segments[k]:
            if p[0] < x < q[0]:
                ys.append(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]))
        if ys:
            return min(ys) - HALF_WIDTH, max(ys) + HALF_WIDTH

    for x in xs:
        bounds = {k: r for k in by if (r := band(k, x)) is not None}
        ordered = sorted(bounds, key=lambda k: sum(bounds[k]))
        uncertain = [
            [i, j]
            for n, i in enumerate(ordered)
            for j in ordered[n + 1 :]
            if bounds[i][1] >= bounds[j][0]
        ]
        orders.append(
            dict(x=x, f=x_to_f(x), top_to_bottom=ordered, uncertain_pairs=uncertain)
        )
    return out, orders


def calculate():
    fs = [F_LO + (F_HI - F_LO) * i / SCAN_STEPS for i in range(SCAN_STEPS + 1)]
    curves = {k: [single_rate(k, f) for f in fs] for k in range(1, 8)}
    crossings = find_crossings(fs, curves)
    switches = top_switches(fs, curves)
    digitized_crossings, digitized_orders = digitized()
    right = [
        dict(k=k, rate=single_rate(k, F_HI), y=rate_to_y(single_rate(k, F_HI)))
        for k in range(1, 8)
    ]
    return dict(
        paper="Shor & Smolin, arXiv:quant-ph/9604006v2, Fig. 3, p. 13",
        method="Table I bilateral-XOR conditional entropy; D=(1-S)/k; deterministic formula evaluation",
        scope=dict(
            f_range=[F_LO, F_HI],
            yield_range=[Y_LO, Y_HI],
            k=list(range(1, 8)),
            scan_intervals=SCAN_STEPS,
            root_interval_tolerance=ROOT_TOL,
            digitized_half_line_width_eps_units=HALF_WIDTH,
            dashed_center_segments_joined=False,
        ),
        right_edge=dict(
            f=F_HI,
            analytic_top_to_bottom=[
                r["k"] for r in sorted(right, key=lambda r: r["rate"], reverse=True)
            ],
            curves=right,
        ),
        first_visible_f=min(
            bisection(lambda x: single_rate(k, x) - Y_LO, F_LO, F_HI) for k in curves
        ),
        pairwise_crossings=crossings,
        top_envelope_switches=switches,
        digitized_segment_crossings=digitized_crossings,
        digitized_order_samples=digitized_orders,
        limitations=[
            "A finite sign-change scan can miss an even-multiplicity/tangent root.",
            "The archived digitization has solid vertices and dashed centers but no original path identifiers; dashed centers are not connected or extrapolated.",
            "Stroke ambiguity uses the prior comparison convention of 2 EPS units per axis.",
        ],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    result = calculate()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with (a.output.parent / "comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "kind",
                "k_a",
                "k_b",
                "f",
                "yield_rate",
                "x_eps",
                "y_eps",
                "method",
                "confidence",
            ]
        )
        for r in result["pairwise_crossings"]:
            w.writerow(
                [
                    "analytic_crossing",
                    r["k_a"],
                    r["k_b"],
                    format(r["f"], ".12f"),
                    format(r["yield_rate"], ".12g"),
                    format(r["x"], ".8f"),
                    "",
                    "scan bracket + bisection",
                    "analytic",
                ]
            )
        for r in result["top_envelope_switches"]:
            w.writerow(
                [
                    "top_switch",
                    r["k_left"],
                    r["k_right"],
                    format(r["f"], ".12f"),
                    format(r["yield_rate"], ".12g"),
                    format(r["x"], ".8f"),
                    "",
                    "upper envelope + bisection",
                    "analytic",
                ]
            )
        for r in result["digitized_segment_crossings"]:
            w.writerow(
                [
                    "digitized_solid_segment_crossing",
                    r["k_a"],
                    r["k_b"],
                    format(r["f"], ".12f"),
                    format(y_to_rate(r["y"]), ".12g"),
                    format(r["x"], ".8f"),
                    format(r["y"], ".4f"),
                    "linear original segment overlap",
                    r["confidence"],
                ]
            )
        for r in result["right_edge"]["curves"]:
            w.writerow(
                [
                    "right_edge_order",
                    r["k"],
                    "",
                    format(F_HI, ".6f"),
                    format(r["rate"], ".12g"),
                    format(PIX_X[1], ".4f"),
                    format(r["y"], ".4f"),
                    "analytic formula",
                    "",
                ]
            )


if __name__ == "__main__":
    main()
