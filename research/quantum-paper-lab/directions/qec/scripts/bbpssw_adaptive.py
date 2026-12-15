"""BBPSSW Fig. 1: unified adaptive sampling and frame clipping (std lib only).

Coarse domain F in [0.51,1] with 25 equally spaced samples, step 49/2400,
using the previously inferred coarse step from E.  One fixed adaptive rule
(midpoint-to-chord error recursion in plot coordinates; a sign-changing
interval is bisected to its first positive midpoint) is applied to all four
curves.  Every finite chord is clipped to the log frame [0,1]x[0,H] and the
clipped chords are kept, including those crossing the frame.  No target
vertex and no per-line parameter is used to build the grid.
"""
import argparse
import csv
import hashlib
import json
from fractions import Fraction
from pathlib import Path

from bbpssw_grid import (DATA, H, ROUND, WIDTH, METHODS, f_at, intersect,
                         load, ordinate, simulate, within, x_at)
from bbpssw_segments import d0_threshold

STEP = Fraction(49, 2400)
COARSE = sorted(float(1 - j*STEP) for j in range(25))   # 0.51 .. 1.0, 25 pts
MAX_DEPTH = 12
PRIMARY_DELTA = 0.001
MAX_NODES = 20000
SWEEP = (0.002, 0.001, 0.0005, 0.0001, 0.00002, 0.000005, 0.000001)


def model_point(f, method):
    """Plot-space point (x, y) for the model, or None if the rate is <=0."""
    rate, _rounds = simulate(f, method)
    if not rate > 0:
        return None
    return (x_at(f), ordinate(rate))


def first_positive(lo, hi, method, depth=0):
    """Coarsest dyadic midpoint in (lo,hi) whose model rate is positive."""
    mid = (lo+hi)/2
    if model_point(mid, method) is not None:
        return mid
    if depth >= MAX_DEPTH or mid == lo or mid == hi:
        return None
    return first_positive(mid, hi, method, depth+1)


def refine_pair(a, b, method, delta, depth=0):
    """Adaptive nodes in [a,b]; both endpoints must have finite y."""
    if depth >= MAX_DEPTH:
        return [a, b]
    pa, pb = model_point(a, method), model_point(b, method)
    if pa is None or pb is None or pb[0] == pa[0]:
        return [a, b]
    m = (a+b)/2
    pm = model_point(m, method)
    if pm is None:
        return [a, b]
    chord_y = pa[1] + (pm[0]-pa[0])*(pb[1]-pa[1])/(pb[0]-pa[0])
    if abs(pm[1]-chord_y) <= delta:
        return [a, b]
    return refine_pair(a, m, method, delta, depth+1)[:-1] + \
        refine_pair(m, b, method, delta, depth+1)


def _inside(p):
    """Inside the closed log frame; 'cross-boundary' means an endpoint outside."""
    return p is not None and 0.0 <= p[0] <= 1.0 and 0.0 <= p[1] <= H


def adaptive_fs(method, delta):
    """All sample F values for one method under the unified rule.

    A sign-changing interval is bisected to its first positive midpoint.
    Midpoint-to-chord error recursion applies only to chords whose two
    endpoints both lie strictly inside the log frame; chords crossing any
    frame edge are kept as the original coarse chord (boundary vertices are
    therefore the clipped coarse chords).
    """
    out, last_none = [], None
    for f in COARSE:
        if model_point(f, method) is None:
            last_none = f
        else:
            if last_none is not None:
                first = first_positive(last_none, f, method)
                if first is not None:
                    out.append(first)
                last_none = None
            out.append(f)
    if not out:
        return []
    result = [out[0]]
    for a, b in zip(out, out[1:]):
        sub = refine_pair(a, b, method, delta) \
            if _inside(model_point(a, method)) and _inside(model_point(b, method)) \
            else [a, b]
        for node in sub[1:]:
            if len(result) >= MAX_NODES:
                raise RuntimeError("adaptive node budget exhausted")
            result.append(node)
    return result


def polyline_nodes(fs, method, delta):
    nodes = [model_point(f, method) for f in fs]
    return [p for p in nodes if p is not None]


def frame_segments(nodes):
    clipped = []
    for a, b in zip(nodes, nodes[1:]):
        part = intersect(a, b, ((0, 1), (0, H)))
        if part:
            clipped.append(part)
    return clipped


def curve_y(segments, x):
    """Interpolate the polyline at x, clamping into a segment within ROUND."""
    for a, b in segments:
        if b[0] == a[0]:
            continue
        lo, hi = (a[0], b[0]) if a[0] < b[0] else (b[0], a[0])
        if lo - ROUND <= x <= hi + ROUND:
            xx = min(max(x, lo), hi)
            return a[1] + (xx-a[0])*(b[1]-a[1])/(b[0]-a[0])
    return None


def _tight_failures(rows):
    """Strict half-last-digit failures under the tightest bound that matters."""
    segs = {m: frame_segments(polyline_nodes(adaptive_fs(m, 5e-6), m, 5e-6))
            for m in METHODS}
    return [dict(vertex=r["vertex"], method=r["method"], x=r["x"], y=r["y"])
            for r in rows
            if not within(r["x"], r["y"], segs[r["method"]], ROUND, True)]


def audit(delta=PRIMARY_DELTA):
    points, archived = load("vertices.csv"), load("figure1.csv")
    assert len(points) == len(archived) == 114

    coarse_nodes, coarse_segments, segments = {}, {}, {}
    for m in METHODS:
        coarse_nodes[m] = [p for p in (model_point(f, m) for f in COARSE)
                           if p is not None]
        coarse_segments[m] = frame_segments(coarse_nodes[m])
        segments[m] = frame_segments(polyline_nodes(adaptive_fs(m, delta), m, delta))

    rows = []
    for i, (r, old) in enumerate(zip(points, archived)):
        m, x, y = r["method"], float(r["x"]), float(r["y"])
        assert (m, x, y) == (old["method"], float(old["x"]), float(old["y"]))
        val, rounds = simulate(f_at(x), m)
        py = curve_y(segments[m], x)
        rows.append(dict(
            vertex=i, method=m, x=x, y=y,
            paper=10**(3*y/H-3), bell_direct=val, rounds=rounds,
            adaptive_poly_y=py, adaptive_delta=None if py is None else py-y,
            coarse_poly_y=curve_y(coarse_segments[m], x),
            coarse_visual=within(x, y, coarse_segments[m], WIDTH),
            visual=within(x, y, segments[m], WIDTH),
            rounded=within(x, y, segments[m], ROUND, True)))

    curves, midpoint_shapes = {}, {}
    for m in METHODS:
        mv = [r for r in rows if r["method"] == m]
        vis = rnd = 0
        fail_vis, fail_rnd = [], []
        for a, b in zip(mv, mv[1:]):
            mx, my = (a["x"]+b["x"])/2, (a["y"]+b["y"])/2
            ok_v = within(mx, my, segments[m], WIDTH)
            ok_r = within(mx, my, segments[m], ROUND, True)
            vis += ok_v
            rnd += ok_r
            if not ok_v:
                fail_vis.append((round(mx, 6), round(my, 6)))
            if not ok_r:
                fail_rnd.append((round(mx, 6), round(my, 6)))
        midpoint_shapes[m] = dict(segments=sum(1 for _ in zip(mv, mv[1:])),
                                  visual=vis, rounded=rnd,
                                  fail_visual=fail_vis,
                                  fail_rounded=fail_rnd[:10])
        curves[m] = dict(points=len(mv), nodes=len(adaptive_fs(m, delta)),
                         coarse_nodes=len(coarse_nodes[m]),
                         visual=sum(r["visual"] for r in mv),
                         rounded=sum(r["rounded"] for r in mv),
                         coarse_visual=sum(r["coarse_visual"] for r in mv),
                         clipped_ends=[segments[m][0], segments[m][-1]])

    sweep = {}
    for d in SWEEP:
        segs = {m: frame_segments(polyline_nodes(adaptive_fs(m, d), m, d))
                for m in METHODS}
        nodes = {m: len(adaptive_fs(m, d)) for m in METHODS}
        sweep["%g" % d] = dict(
            nodes_total=sum(nodes.values()), nodes=nodes,
            visual=sum(within(r["x"], r["y"], segs[r["method"]], WIDTH)
                       for r in rows),
            rounded=sum(within(r["x"], r["y"], segs[r["method"]], ROUND, True)
                        for r in rows))

    d0f = d0_threshold(0.0)
    d0f001 = d0_threshold(.001)
    d0 = [r for r in rows if r["method"] == "D0"]
    dm = [r for r in rows if r["method"] == "DM"]
    dr = [r for r in rows if r["method"] == "DR"]
    ev = [r for r in rows if r["method"] == "E"]
    dm_left = next(r for r in dm if r["x"] == 0.0)
    e_left = next(r for r in ev if r["x"] == 0.0)
    dr_bottom = next(r for r in dr if r["y"] == 0.0)
    d0_bottom = next(r for r in d0 if r["y"] == 0.0)
    d0_first = next(r for r in d0 if r["y"] > 0.0)
    d0_node_f = adaptive_fs("D0", delta)[0] if adaptive_fs("D0", delta) else None
    d0_node = model_point(d0_node_f, "D0") if d0_node_f is not None else None

    metrics = dict(
        scope=__doc__,
        step="49/2400",
        coarse=dict(samples=len(COARSE), F_min=COARSE[0], F_max=COARSE[-1]),
        delta=dict(primary=delta, max_depth=MAX_DEPTH,
                   max_nodes=MAX_NODES),
        rule="unified: onset intervals bisect to the first positive midpoint; "
             "midpoint-to-chord error recursion when the plot-space gap "
             "exceeds delta; every finite chord clipped to [0,1]x[0,H] and kept; "
             "same delta and depth for all curves; no per-vertex or "
             "per-line parameters",
        tolerances=dict(half_last_digit=ROUND, half_line_width=WIDTH),
        points=len(rows),
        coarse_only=dict(visual=sum(r["coarse_visual"] for r in rows),
                         per_curve={m: curves[m]["coarse_visual"]
                                    for m in METHODS}),
        primary_delta=dict(visual=sum(r["visual"] for r in rows),
                           rounded=sum(r["rounded"] for r in rows)),
        sweep=sweep,
        tight_failures_rounded=_tight_failures(rows),
        curves=curves,
        midpoint_shapes=midpoint_shapes,
        key=dict(
            d0_threshold=dict(F=d0f, x=x_at(d0f)),
            d0_first_finite=dict(
                vertex=d0_first["vertex"], paper_x=d0_first["x"],
                paper_y=d0_first["y"],
                node_x=d0_node[0] if d0_node else None,
                node_y=d0_node[1] if d0_node else None,
                poly_y=d0_first["adaptive_poly_y"],
                delta=d0_first["adaptive_delta"],
                visual=d0_first["visual"], rounded=d0_first["rounded"]),
            d0_bottom=dict(
                paper_x=d0_bottom["x"], paper_y=d0_bottom["y"],
                threshold_x=x_at(d0f), residual=x_at(d0f)-d0_bottom["x"],
                rate001_F=d0f001, rate001_x=x_at(d0f001),
                poly_y=d0_bottom["adaptive_poly_y"],
                visual=d0_bottom["visual"], rounded=d0_bottom["rounded"]),
            dm_left=dict(paper_y=dm_left["y"], poly_y=dm_left["adaptive_poly_y"],
                         delta=dm_left["adaptive_delta"],
                         visual=dm_left["visual"], rounded=dm_left["rounded"]),
            dr_bottom=dict(paper_x=dr_bottom["x"],
                           poly_y=dr_bottom["adaptive_poly_y"],
                           delta=dr_bottom["adaptive_delta"],
                           visual=dr_bottom["visual"],
                           rounded=dr_bottom["rounded"]),
            e_left=dict(paper_y=e_left["y"], poly_y=e_left["adaptive_poly_y"],
                        delta=e_left["adaptive_delta"],
                        visual=e_left["visual"], rounded=e_left["rounded"])),
        failures_visual=[dict(vertex=r["vertex"], method=r["method"],
                              x=r["x"], y=r["y"]) for r in rows
                         if not r["visual"]],
        failures_rounded=[dict(vertex=r["vertex"], method=r["method"],
                               x=r["x"], y=r["y"]) for r in rows
                          if not r["rounded"]],
        max_bell_matrix_delta=max(abs(r["bell_direct"]-float(o["simulation"]))
                                  for r, o in zip(rows, archived)),
        round_mismatches=[r["vertex"] for r, o in zip(rows, archived)
                          if o["rounds"] and r["rounds"] != int(o["rounds"])],
        sources={n: hashlib.sha256((DATA/n).read_bytes()).hexdigest()
                 for n in ("vertices.csv", "figure1.csv", "protocol.md")})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--delta", type=float, default=PRIMARY_DELTA)
    args = parser.parse_args()
    if not 0 < args.delta < float("inf"):
        parser.error("--delta must be finite and positive")
    metrics, rows = audit(args.delta)
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir/"metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
    with (args.outdir/"comparison.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: metrics[k] for k in
                      ("points", "primary_delta", "sweep", "key")}))


if __name__ == "__main__":
    main()
