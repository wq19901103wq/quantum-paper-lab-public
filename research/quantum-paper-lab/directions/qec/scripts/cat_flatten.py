"""Recursive-flatten + integer-round + arc-length-dash rendering for DSS v3 Fig. 8.

Recomputes the physical rates through ``cat_capacity.single_rate`` and compares the
archived 1259 figure vertices against (a) the archived physical rate baseline, (b) a
recursively flattened Bezier polyline rounded to integer PS units, and (c) for the
even (dashed) curves, an arc-length dash rendering of the rounded polyline.

The flattening tolerance and depth are inferred from the four SOLID curves only;
the dashed curves are held out.  Dash pitch/length are measured diagnostics used
for the supplementary dash-rendered column.  One fixed rule for all seven curves;
no per-line tuning. The dash diagnostics are in-sample.

stdlib-only; run:  python3 -B scripts/cat_flatten.py --output DIR/metrics.json
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from cat_capacity import BASE, ARCHIVE, read, sample_grid, polyline_distance
from cat_strokes import anchors, SAMPLING_SHA
from cat_bezier import controls, coefficients, nearest
from cat_interpolation import evaluate

TOLERANCE = 2.0
GRID = (0.25, 0.5, 1.0, 1.5, 2.0)
DEPTHS = (4, 6, 8)
FIELDS = ("continuous", "flat", "dash_rendered")


def split(ctrl, t=0.5):
    """De Casteljau split of a four-point control polygon at t."""
    p = [tuple(pt) for pt in ctrl]
    l1 = [((1 - t)*p[i][0] + t*p[i+1][0], (1 - t)*p[i][1] + t*p[i+1][1]) for i in range(3)]
    l2 = [((1 - t)*l1[i][0] + t*l1[i+1][0], (1 - t)*l1[i][1] + t*l1[i+1][1]) for i in range(2)]
    mid = ((1 - t)*l2[0][0] + t*l2[1][0], (1 - t)*l2[0][1] + t*l2[1][1])
    return (p[0], l1[0], l2[0], mid), (mid, l2[1], l1[2], p[3])


def flatness(ctrl, eps):
    """Max distance of the two control points to the chord P0-P3, <= eps."""
    x0, y0 = ctrl[0]
    x3, y3 = ctrl[3]
    dx, dy = x3 - x0, y3 - y0
    L2 = dx*dx + dy*dy
    for (x, y) in ctrl[1:3]:
        tt = ((x - x0)*dx + (y - y0)*dy)/L2 if L2 else 0.0
        tt = max(0.0, min(1.0, tt))
        if math.hypot((x - x0) - tt*dx, (y - y0) - tt*dy) > eps:
            return False
    return True


def _leaves(ctrl, eps, depth):
    out = []

    def rec(c, d):
        if d >= depth or flatness(c, eps):
            out.append(c)
        else:
            left, right = split(c)
            rec(left, d + 1)
            rec(right, d + 1)

    rec(ctrl, 0)
    return out


def flatten_curve(p, eps, depth, integer=False):
    """Flatten curve p to a polyline; optionally round to integer PS units."""
    chains = []
    for seg in controls(anchors(p)):
        leaves = _leaves(seg, eps, depth)
        chains.append([seg[0]] + [leaf[3] for leaf in leaves])
    pts = [chains[0][0]]
    for ch in chains:
        pts += ch[1:]
    return [(round(x), round(y)) for x, y in pts] if integer else pts


def cumulative(points):
    s, acc = [0.0], 0.0
    for a, b in zip(points, points[1:]):
        acc += math.dist(a, b)
        s.append(acc)
    return s


def _pos(points, s, idx, arc):
    x0, y0 = points[idx]
    x1, y1 = points[idx + 1]
    seg_len = s[idx + 1] - s[idx]
    tt = (arc - s[idx])/seg_len if seg_len else 0.0
    return (x0 + tt*(x1 - x0), y0 + tt*(y1 - y0))


def dash_segments(points, dash, pitch, phase=0.0):
    """Chords covered by pen-down intervals of the arc-length dash pattern."""
    if dash <= 0 or pitch < dash:
        raise ValueError("need 0 < dash <= pitch")
    s = cumulative(points)
    total = s[-1]
    spans, k = [], phase % pitch
    if k + dash > pitch:
        k -= pitch
    while k < total:
        a, b = max(0., k), min(total, k + dash)
        ia = next(i for i in range(len(s) - 1) if s[i + 1] >= a - 1e-9)
        ib = next(i for i in range(len(s) - 1) if s[i + 1] >= b - 1e-9)
        path = [_pos(points, s, ia, a), *points[ia+1:ib+1], _pos(points, s, ib, b)]
        spans.extend(zip(path, path[1:]))
        k += pitch
    return spans


def dist_to_spans(x, y, spans):
    best = math.inf
    for (ax, ay), (bx, by) in spans:
        dx, dy = bx - ax, by - ay
        u, v = x - ax, y - ay
        tt = max(0.0, min(1.0, (u*dx + v*dy)/(dx*dx + dy*dy))) if dx*dx + dy*dy else 0.0
        best = min(best, math.hypot(u - tt*dx, v - tt*dy))
    return best


def _refine(pt, curves, seg):
    cs = curves[seg]

    def dist(t):
        return math.hypot(*(evaluate(c, t) - v for c, v in zip(cs, pt)))

    a, b = 0.0, 1.0
    gold = (math.sqrt(5) - 1)/2
    x1, x2 = b - gold*(b - a), a + gold*(b - a)
    f1, f2 = dist(x1), dist(x2)
    for _ in range(90):
        if f1 < f2:
            b, x2, f2 = x2, x1, f1
            x1 = b - gold*(b - a)
            f1 = dist(x1)
        else:
            a, x1, f1 = x1, x2, f2
            x2 = a + gold*(b - a)
            f2 = dist(x2)
    return (a + b)/2


def length(cs, t, steps=140):
    """Integrate |B'(u)| from 0 to t, with coefficients in ascending order."""
    nodes = ((-.8611363115940526, .3478548451374538), (-.3399810435848563, .6521451548625461),
             (.3399810435848563, .6521451548625461), (.8611363115940526, .3478548451374538))
    deriv = [(c[1], 2*c[2], 3*c[3]) for c in cs]
    h = t/(2*steps)
    return h*math.fsum(w*math.hypot(*(evaluate(c, h*(2*i+1+x)) for c in deriv))
                       for i in range(steps) for x,w in nodes)


def segment_prefix(curves):
    prefix = [0.]
    for cs in curves:
        prefix.append(prefix[-1]+length(cs, 1.))
    return prefix


def dash_arc_stats(p, vertices):
    """Per-dash (line, lead_arc, arc_length) along the continuous Bezier."""
    curves = [coefficients(c) for c in controls(anchors(p))]
    prefix = segment_prefix(curves)
    groups = {}
    for v in vertices:
        if v["method"] == f"cat_{p}":
            groups.setdefault(int(v["line"]), []).append((float(v["x"]), float(v["y"])))
    stats = []
    for ln, pair in groups.items():
        if len(pair) != 2:
            continue
        arcs = []
        for pt in pair:
            _, seg = nearest(pt, curves)
            t = _refine(pt, curves, seg)
            arcs.append(prefix[seg] + length(curves[seg], t))
        stats.append((ln, min(arcs), max(arcs) - min(arcs)))
    return stats


def load_vertices():
    return [r for r in csv.DictReader(read(BASE/"vertices.csv", ARCHIVE))
            if r["figure"] == "8"]


def rows_for(rows, p):
    return [r for r in rows if r["method"] == f"cat_{p}"]


def infer_flatten_params(vertices):
    """Choose (eps, depth) on the four SOLID curves only; dashed held out."""
    best = None
    for eps in GRID:
        polys = {p: flatten_curve(p, eps, DEPTHS[0], integer=True) for p in (1, 3, 5, 7)}
        for depth in DEPTHS:
            if depth != DEPTHS[0]:
                polys = {p: flatten_curve(p, eps, depth, integer=True) for p in (1, 3, 5, 7)}
            outside = max_d = 0
            for p, poly in polys.items():
                for v in rows_for(vertices, p):
                    d = polyline_distance(float(v["x"]), float(v["y"]), poly)
                    outside += d > TOLERANCE
                    max_d = max(max_d, d)
            key = (outside, max_d)
            if best is None or key < best[:2]:
                best = (outside, max_d, eps, depth)
    return best


def summarize(rs, field):
    values = []
    for r in rs:
        v = r[field]
        if not (isinstance(v, float) and math.isnan(v)):
            values.append((v, r))
    values.sort(key=lambda pair: pair[0], reverse=True)
    if not values:
        return dict(count=0, outside=0, max_distance_ps=None, worst=None)
    worst_v, worst_r = values[0]
    return dict(count=len(values), outside=sum(v > TOLERANCE for v, _ in values),
                max_distance_ps=worst_v,
                worst=dict(line=worst_r["line"], x=worst_r["x"], y=worst_r["y"]))


def calculate():
    vertices = load_vertices()
    if len(vertices) != 1259:
        raise ValueError("archived vertex population changed")
    previous = {(r["method"], float(r["x"]), float(r["y"])): float(r["curve_distance_ps"])
                for r in csv.DictReader(read(BASE/"sampling.csv", SAMPLING_SHA))}

    solid_outside, _, eps, depth = infer_flatten_params(vertices)

    dash_stats = {}
    dash_lens, pitches, leads = [], [], []
    for p in (2, 4, 6):
        stats = dash_arc_stats(p, vertices)
        dash_stats[f"cat_{p}"] = stats
        dash_lens.extend(s[2] for s in stats)
        ordered = sorted(stats)
        prev_good = None
        for ln, lead, _ in ordered:
            if prev_good is not None:
                pitches.append(lead - prev_good)
            prev_good = lead
        leads.extend(lead for _, lead, _ in stats)
    dash = float(sorted(dash_lens)[len(dash_lens)//2])
    pitch = float(sorted(pitches)[len(pitches)//2])
    # pattern phase aligned to the median observed lead position
    phase = float(sorted(lead % pitch for lead in leads)[len(leads)//2])

    rows = []
    for p in range(1, 8):
        poly = flatten_curve(p, eps, depth, integer=True)
        first_y = anchors(p, False)[1][1]
        dash_spans = dash_segments(poly, dash, pitch, phase) if not p % 2 else []
        for v in rows_for(vertices, p):
            x, y = float(v["x"]), float(v["y"])
            flat = polyline_distance(x, y, poly)
            dr = dist_to_spans(x, y, dash_spans) if p % 2 == 0 else float("nan")
            rows.append(dict(method=f"cat_{p}", line=int(v["line"]), x=x, y=y,
                             style="solid" if p % 2 else "dashed",
                             first_segment=y >= first_y,
                             continuous=previous[f"cat_{p}", x, y],
                             flat=flat, dash_rendered=dr, tolerance_ps=TOLERANCE))
    if sum(r["first_segment"] for r in rows) != 209:
        raise ValueError("first-segment grouping changed")

    def group(rs):
        return {m: summarize(rs, m) for m in FIELDS}

    result = dict(
        paper="quant-ph/9706061v3", figure=8, diagnostic_only=True,
        tolerance_ps=TOLERANCE, training_steps=0,
        selection=("one fixed recursive-flatten+round+dash rule; "
                   "flatten parameters from solid curves only"),
        rule=dict(control="adjacent-chord-limited Bezier",
                  flatten="recursive binary split; control-to-chord flatness",
                  rounded="integer PS units", dash="arc-length break of rounded polyline"),
        inferred_flatten=dict(eps=eps, depth=depth, solid_outside=solid_outside),
        dash_pattern=dict(dash_ps=dash, pitch_ps=pitch, phase_ps=phase,
                          note="in-sample upper medians of lengths, consecutive lead gaps and lead phases"),
        physics=dict(model="depolarizing P(X)=P(Y)=P(Z)=(1-F)/3; max-mix input; all syndromes",
                     rate_recomputed=True,
                     first_positive_rate={f"cat_{p}": sample_grid(p)[1][1] for p in range(1, 8)}),
        overall=group(rows),
        by_curve={f"cat_{p}": group(rows_for(rows, p)) for p in range(1, 8)},
        by_style={s: group([r for r in rows if r["style"] == s]) for s in ("solid", "dashed")},
        by_region={s: group([r for r in rows if r["first_segment"] == b])
                   for s, b in (("first", True), ("remaining", False))},
        dash_arc_lengths={k: [list(t) for t in v] for k, v in dash_stats.items()},
        inputs={str(p.relative_to(BASE.parents[1])): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (BASE/"vertices.csv", BASE/"sampling.csv",
                          *[Path(__file__).with_name(n) for n in
                            ("cat_flatten.py", "cat_capacity.py", "cat_bezier.py",
                             "cat_interpolation.py", "cat_strokes.py")])})
    return result, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="path of metrics.json; comparison.csv written beside it")
    args = parser.parse_args()
    result, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if isinstance(v, float) and math.isnan(v) else v)
                             for k, v in r.items()})


if __name__ == "__main__":
    main()
