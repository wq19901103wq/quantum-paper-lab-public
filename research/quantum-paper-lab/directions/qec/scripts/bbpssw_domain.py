"""BBPSSW Fig. 1: unified adaptive sampling with the visible-domain entry rule.

Same coarse domain F in [0.51,1] with 25 equally spaced samples (step 49/2400)
and the same unified midpoint-to-chord error recursion (delta, max depth) as
bbpssw_adaptive.py.  The only new rule: whenever an onset jump from a
non-positive yield to the first positive sample crosses the visible lower
bound of the log frame, the real entry point at rate 10^-3 is located by
bisection in the original rate space and that node (plot y = 0) is inserted
before the first positive sample; the rest is subdivided by the same chord
error.  Every finite chord is clipped to the log frame [0,1]x[0,H].  No
per-method, per-vertex or per-line parameter is used; target vertices are read
only after the polyline has been built.
"""
import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

from bbpssw_grid import (DATA, H, ROUND, WIDTH, METHODS, entropy, f_at,
                         intersect, load, ordinate, simulate, step, within, x_at)
from bbpssw_segments import d0_threshold

STEP = Fraction(49, 2400)
COARSE = sorted(float(1 - j*STEP) for j in range(25))   # 0.51 .. 1.0, 25 pts
MAX_DEPTH = 12
PRIMARY_DELTA = 0.001
MAX_NODES = 20000
VISIBLE = 0.001            # lowest positive visible yield on the log axis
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


def visible_entry(lo, hi, method):
    """Real F where the rate crosses the visible bound 1e-3, or None.

    Bisection in the original yield space; because ordinate(1e-3)=0, the
    returned F maps to the log-frame bottom (plot y = 0).
    """
    if not simulate(hi, method)[0] > VISIBLE:
        return None
    a, b = lo, hi
    for _ in range(MAX_DEPTH):
        mid = (a+b)/2
        if simulate(mid, method)[0] > VISIBLE:
            b = mid
        else:
            a = mid
    return (a+b)/2


def build_sequence(method):
    """Ordered (F, plot point) samples for one method under the unified rule."""
    seq, last_none = [], None
    for f in COARSE:
        p = model_point(f, method)
        if p is None:
            last_none = f
        else:
            if last_none is not None:
                e = visible_entry(last_none, f, method)
                if e is not None:
                    seq.append((e, (x_at(e), 0.0)))
                else:
                    first = first_positive(last_none, f, method)
                    if first is not None:
                        seq.append((first, model_point(first, method)))
                last_none = None
            seq.append((f, p))
    return seq


def refine_seg(a, b, method, delta, depth=0):
    """Adaptive (F, plot point) nodes in [a,b]; both endpoints finite."""
    if depth >= MAX_DEPTH:
        return [a, b]
    pa, pb = a[1], b[1]
    if pb[0] == pa[0]:
        return [a, b]
    m = (a[0]+b[0])/2
    pm = model_point(m, method)
    if pm is None:
        return [a, b]
    chord_y = pa[1] + (pm[0]-pa[0])*(pb[1]-pa[1])/(pb[0]-pa[0])
    if abs(pm[1]-chord_y) <= delta:
        return [a, b]
    return (refine_seg(a, (m, pm), method, delta, depth+1)[:-1]
            + refine_seg((m, pm), b, method, delta, depth+1))


def _inside(p):
    """Inside the closed log frame; 'cross-boundary' means an endpoint outside."""
    return p is not None and 0.0 <= p[0] <= 1.0 and 0.0 <= p[1] <= H


def domain_fs(method, delta):
    """All adaptive nodes for one method as (F, plot point) pairs.

    A sign-changing onset interval that crosses the visible lower bound is
    bisected in the rate space to its 12-step rate=1e-3 entry point (plot y=0).
    Midpoint-to-chord error recursion applies only to chords whose two
    endpoints both lie inside the log frame; chords crossing any frame edge are
    kept as the original coarse chord and clipped afterwards.
    """
    seq = build_sequence(method)
    if not seq:
        return []
    result = [seq[0]]
    for a, b in zip(seq, seq[1:]):
        sub = (refine_seg(a, b, method, delta)
               if _inside(a[1]) and _inside(b[1]) else [a, b])
        for node in sub[1:]:
            if len(result) >= MAX_NODES:
                raise RuntimeError("adaptive node budget exhausted")
            result.append(node)
    return result


def polyline_points(fs):
    return [p for _f, p in fs]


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
    """Strict half-last-digit failures at the fixed diagnostic tolerance."""
    segs = {m: frame_segments(polyline_points(domain_fs(m, 5e-6)))
            for m in METHODS}
    return [dict(vertex=r["vertex"], method=r["method"], x=r["x"], y=r["y"])
            for r in rows
            if not within(r["x"], r["y"], segs[r["method"]], ROUND, True)]


def formula_crosscheck():
    """Std-lib renewal against the archived formula table (read after build)."""
    rows = load("formulas.csv")
    max_p = max_net = max_e = 0.0
    for r in rows:
        f = float(r["F"])
        rv = (1-f)/3
        keep, _q = step((f, rv, rv, rv), False)
        max_p = max(max_p, abs(keep - float(r["p_reference"])))
        net = 1 - entropy((f, rv, rv, rv))
        max_net = max(max_net, abs(net - float(r["net_reference"])))
        t = .5 + math.sqrt(max(0., f*(1-f)))
        max_e = max(max_e, abs(entropy((t, 1-t)) - float(r["E_reference"])))
    return dict(points=len(rows), max_p_delta=max_p,
                max_net_delta=max_net, max_E_delta=max_e)


def audit(delta=PRIMARY_DELTA):
    coarse_nodes, coarse_segments, segments = {}, {}, {}
    for m in METHODS:
        coarse_nodes[m] = [p for p in (model_point(f, m) for f in COARSE)
                           if p is not None]
        coarse_segments[m] = frame_segments(coarse_nodes[m])
        segments[m] = frame_segments(polyline_points(domain_fs(m, delta)))

    points, archived = load("vertices.csv"), load("figure1.csv")
    assert len(points) == len(archived) == 114

    rows = []
    for i, (r, old) in enumerate(zip(points, archived)):
        m, x, y = r["method"], float(r["x"]), float(r["y"])
        assert (m, x, y) == (old["method"], float(old["x"]), float(old["y"]))
        val, rounds = simulate(f_at(x), m)
        paper = 10**(3*y/H-3)
        py = curve_y(segments[m], x)
        rows.append(dict(
            vertex=i, method=m, x=x, y=y,
            paper=paper, bell_direct=val, direct_delta=val-paper,
            matrix_archive=float(old["simulation"]),
            bell_matrix_delta=val-float(old["simulation"]),
            rounds=rounds,
            domain_poly_y=py, domain_delta=None if py is None else py-y,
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
        curves[m] = dict(points=len(mv), nodes=len(domain_fs(m, delta)),
                         coarse_nodes=len(coarse_nodes[m]),
                         visual=sum(r["visual"] for r in mv),
                         rounded=sum(r["rounded"] for r in mv),
                         coarse_visual=sum(r["coarse_visual"] for r in mv),
                         clipped_ends=[segments[m][0], segments[m][-1]])

    sweep = {}
    for d in SWEEP:
        segs = {m: frame_segments(polyline_points(domain_fs(m, d)))
                for m in METHODS}
        nodes = {m: len(domain_fs(m, d)) for m in METHODS}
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
    d0_seq = domain_fs("D0", delta)
    d0_entry = d0_seq[0][1] if d0_seq else None

    metrics = dict(
        scope=__doc__,
        step="49/2400",
        coarse=dict(samples=len(COARSE), F_min=COARSE[0], F_max=COARSE[-1]),
        delta=dict(primary=delta, max_depth=MAX_DEPTH,
                   max_nodes=MAX_NODES),
        visible_bound=VISIBLE,
        rule="unified domain-entry rule: same 25 coarse samples, same delta and "
             "max depth as bbpssw_adaptive.py; the only new rule is that every "
             "onset jump from a non-positive yield to the first positive sample "
             "that crosses the visible lower bound inserts the 12-step rate=1e-3 "
             "entry point (bisection in the rate space) at plot y=0 before the "
             "first positive sample, then subdivides with the same chord error; "
             "every finite chord clipped to [0,1]x[0,H] and kept; no per-method, "
             "per-vertex or per-line parameter; targets read after building",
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
                poly_y=d0_first["domain_poly_y"],
                delta=d0_first["domain_delta"],
                visual=d0_first["visual"], rounded=d0_first["rounded"]),
            d0_bottom=dict(
                paper_x=d0_bottom["x"], paper_y=d0_bottom["y"],
                threshold_x=x_at(d0f), residual=x_at(d0f)-d0_bottom["x"],
                entry_F=d0f001, entry_x=x_at(d0f001), entry_y=0.0,
                entry_residual=x_at(d0f001)-d0_bottom["x"],
                node_entry=d0_entry,
                poly_y=d0_bottom["domain_poly_y"],
                visual=d0_bottom["visual"], rounded=d0_bottom["rounded"]),
            dm_left=dict(paper_y=dm_left["y"], poly_y=dm_left["domain_poly_y"],
                         delta=dm_left["domain_delta"],
                         visual=dm_left["visual"], rounded=dm_left["rounded"]),
            dr_bottom=dict(paper_x=dr_bottom["x"],
                           poly_y=dr_bottom["domain_poly_y"],
                           delta=dr_bottom["domain_delta"],
                           visual=dr_bottom["visual"],
                           rounded=dr_bottom["rounded"]),
            e_left=dict(paper_y=e_left["y"], poly_y=e_left["domain_poly_y"],
                        delta=e_left["domain_delta"],
                        visual=e_left["visual"], rounded=e_left["rounded"])),
        formula=formula_crosscheck(),
        failures_visual=[dict(vertex=r["vertex"], method=r["method"],
                              x=r["x"], y=r["y"]) for r in rows
                         if not r["visual"]],
        failures_rounded=[dict(vertex=r["vertex"], method=r["method"],
                               x=r["x"], y=r["y"]) for r in rows
                          if not r["rounded"]],
        max_bell_matrix_delta=max(abs(r["bell_matrix_delta"])
                                  for r in rows),
        round_mismatches=[r["vertex"] for r, o in zip(rows, archived)
                          if o["rounds"] and r["rounds"] != int(o["rounds"])],
        sources={n: hashlib.sha256((DATA/n).read_bytes()).hexdigest()
                 for n in ("vertices.csv", "figure1.csv", "formulas.csv",
                           "protocol.md")})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path, help="Bell recursion only unless --with-gates")
    dest.add_argument("--output", type=Path, help="Combined metrics.json (requires NumPy and Matplotlib)")
    parser.add_argument("--with-gates", action="store_true")
    parser.add_argument("--figure", type=Path, help="Optional v2 PostScript for the gate simulation")
    parser.add_argument("--delta", type=float, default=PRIMARY_DELTA)
    args = parser.parse_args()
    if not 0 < args.delta < float("inf"):
        parser.error("--delta must be finite and positive")
    if args.output:
        args.outdir = args.output.parent
    if args.with_gates or args.output or args.figure:
        if args.delta != PRIMARY_DELTA:
            parser.error("The gate check uses only the fixed primary delta")
        from bbpssw_domain_check import run
        gate_metrics = run(args.outdir, args.figure)
    else:
        gate_metrics = None
    metrics, rows = audit(args.delta)
    if gate_metrics:
        metrics["gates"] = gate_metrics
        metrics["paper_reproduced"] = gate_metrics["paper_reproduced"]
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.output or args.outdir/"metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
    with (args.outdir/"comparison.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, lineterminator="\n", fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: metrics[k] for k in
                      ("points", "primary_delta", "coarse_only", "sweep",
                       "key", "formula", "tight_failures_rounded",
                       "midpoint_shapes", "failures_visual",
                       "failures_rounded")}))


if __name__ == "__main__":
    main()
