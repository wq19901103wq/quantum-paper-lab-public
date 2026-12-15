"""Uniform-coordinate registration of DSS Fig. 8; Python 3.11 stdlib."""
import argparse
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path

from cat_caps import calculate as caps_calculate
from cat_bezier import controls
from cat_strokes import anchors

EPS = 2e-6
GUARD = 1e-8
GAP = 1e-4
BUDGET = 4095


def split(c):
    a, b, d, e = c
    def mid(u, v):
        return tuple((x+y)/2 for x, y in zip(u, v))
    ab, bd, de = mid(a, b), mid(b, d), mid(d, e)
    left, right = mid(ab, bd), mid(bd, de)
    center = mid(left, right)
    return (a, ab, left, center), (center, right, de, e)


def segment_distance(point, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    norm = dx*dx+dy*dy
    t = max(0., min(1., ((point[0]-a[0])*dx+(point[1]-a[1])*dy)/norm)) if norm else 0.
    return math.hypot(point[0]-a[0]-t*dx, point[1]-a[1]-t*dy)


def box_distance(point, control):
    box = math.hypot(*(max(min(v)-q, 0., q-max(v))
                       for q, v in zip(point, zip(*control))))
    a, b = control[0], control[-1]
    # Convexity of distance to a segment bounds the whole Bezier tube.
    width = max(segment_distance(c, a, b) for c in control[1:3])
    return max(box, segment_distance(point, a, b)-width, 0.)


def distance_bounds(point, curves, eps=EPS):
    """Convex-hull box lower bounds; curve endpoints give upper bounds.

    Adaptive subdivision covers every parameter interval, including loops.
    GUARD is an explicit floating-point cushion, not interval arithmetic.
    """
    best = min(math.dist(point, c[k]) for c in curves for k in (0, 3))
    heap = []
    serial = 0
    for c in curves:
        heapq.heappush(heap, (box_distance(point, c), serial, c))
        serial += 1
    while heap and best-heap[0][0] > eps:
        lower, _, c = heapq.heappop(heap)
        if lower >= best:
            continue
        children = split(c)
        best = min(best, math.dist(point, children[0][-1]))
        for child in children:
            lo = box_distance(point, child)
            if lo <= best:
                heapq.heappush(heap, (lo, serial, child))
                serial += 1
    lower = min(best, heap[0][0]) if heap else best
    return max(0., lower-GUARD), best+GUARD


def search(evaluate, budget=BUDGET, gap=GAP):
    """Best-first Lipschitz subdivision of the entire closed offset square.

    evaluate(center, radius) returns bounds on the full point maximum there.
    Pruned boxes have lower bound >= incumbent and need no further work.
    """
    heap = []
    best = math.inf
    witness = None
    count = 0
    serial = 0
    def visit(box, inherited):
        nonlocal best, witness, count, serial
        x0, x1, y0, y1 = box
        center = ((x0+x1)/2, (y0+y1)/2)
        radius = math.hypot((x1-x0)/2, (y1-y0)/2)
        lo, hi = evaluate(center, radius)
        count += 1
        if hi < best:
            best, witness = hi, center
        lb = max(inherited, 0., lo-radius-GUARD)
        heapq.heappush(heap, (lb, serial, box))
        serial += 1
    visit((-.5, .5, -.5, .5), 0.)
    while heap and count+2 <= budget:
        if best-min(best, heap[0][0]) <= gap:
            break
        lb, _, box = heapq.heappop(heap)
        if lb >= best:
            continue
        x0, x1, y0, y1 = box
        if x1-x0 >= y1-y0:
            mid = (x0+x1)/2
            children = ((x0, mid, y0, y1), (mid, x1, y0, y1))
        else:
            mid = (y0+y1)/2
            children = ((x0, x1, y0, mid), (x0, x1, mid, y1))
        for child in children:
            visit(child, lb)
    lower = min(best, heap[0][0]) if heap else best
    return dict(lower_ps=lower, upper_ps=best, offset=list(witness),
                centers=count, active_boxes=len(heap),
                budget_exhausted=count+2 > budget and best-lower > gap,
                gap_ps=best-lower)


def calculate():
    baseline, rows = caps_calculate()
    curves = {p: controls(anchors(p)) for p in range(1, 8)}
    if baseline["overall"]["after"]["outside"] != 1:
        raise ValueError("square-cap baseline changed")
    if baseline["status_counts"]["short_unresolved"] != 70:
        raise ValueError("short strokes changed")
    # Recompute enclosure at zero, not merely inherit root-based distances.
    zero = [distance_bounds((r["skeleton_x"], r["skeleton_y"]), curves[r["p"]])
            for r in rows]
    global_radius = math.sqrt(.5)
    # Any point excluded here has upper < a fixed global objective lower bound.
    floor = max(lo for lo, hi in zero)-global_radius-GUARD
    candidates = [i for i, (lo, hi) in enumerate(zero)
                  if hi+global_radius+GUARD >= floor]
    calls = 0
    def evaluate(offset, radius):
        nonlocal calls
        norm = math.hypot(*offset)
        lower = max(0., max(lo for lo, hi in zero)-norm-GUARD)
        upper = lower
        # Larger potential offenders first; skipped terms still enter upper.
        order = sorted(candidates, key=lambda i: zero[i][1], reverse=True)
        for i in order:
            potential = zero[i][1]+norm+GUARD
            if potential <= lower:
                upper = max(upper, potential)
                continue
            r = rows[i]
            point = (r["skeleton_x"]+offset[0], r["skeleton_y"]+offset[1])
            lo, hi = distance_bounds(point, curves[r["p"]])
            calls += 1
            lower, upper = max(lower, lo), max(upper, hi)
        # Global exclusion is safe for every point of the domain.
        upper = max(upper, max((zero[i][1]+norm+GUARD
                              for i in range(len(rows)) if i not in candidate_set), default=0.))
        return lower, upper
    candidate_set = set(candidates)
    result = search(evaluate)
    offset = result["offset"]
    final = []
    for r, z in zip(rows, zero):
        point = (r["skeleton_x"]+offset[0], r["skeleton_y"]+offset[1])
        lo, hi = distance_bounds(point, curves[r["p"]])
        final.append(dict(p=r["p"], line=r["line"], endpoint=r["endpoint"],
                          status=r["status"], x=r["x"], y=r["y"],
                          skeleton_x=r["skeleton_x"], skeleton_y=r["skeleton_y"],
                          continuous=r["continuous"], baseline=r["after"],
                          zero_lower=z[0], zero_upper=z[1],
                          dx=offset[0], dy=offset[1], shifted_x=point[0], shifted_y=point[1],
                          distance_lower=lo, distance_upper=hi))
    full_upper = max(r["distance_upper"] for r in final)
    result["upper_ps"] = min(result["upper_ps"], full_upper)
    result["gap_ps"] = result["upper_ps"]-result["lower_ps"]
    result["decision"] = ("feasible" if full_upper <= 2 else
                          "excluded" if result["lower_ps"] > 2 else "unresolved")
    result["full_check_upper_ps"] = full_upper
    result["full_check_inside"] = sum(r["distance_upper"] <= 2 for r in final)
    result["full_check_outside"] = sum(r["distance_lower"] > 2 for r in final)
    result["candidate_points"] = len(candidates)
    result["search_distance_calls"] = calls
    inputs = dict(baseline["inputs"])
    inputs["directions/qec/scripts/cat_registration.py"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    metrics = dict(paper="quant-ph/9706061v3", figure=8, diagnostic_only=True,
                   tolerance_ps=2, training_steps=0, population=1259,
                   baseline=baseline["overall"], status_counts=baseline["status_counts"],
                   zero_enclosure=dict(lower_ps=max(z[0] for z in zero),
                                       upper_ps=max(z[1] for z in zero)),
                   registration=result,
                   protocol=dict(domain=[[-.5, .5], [-.5, .5]], budget=BUDGET,
                                 target_gap_ps=GAP, distance_gap_ps=EPS,
                                 floating_guard_ps=GUARD,
                                 numerical_scope="geometric enclosures with floating cushion; not formal interval arithmetic",
                                 selection="smallest verified center upper bound; entire closed square covered"),
                   inputs=inputs)
    return metrics, final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
