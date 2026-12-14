"""Fixed PCHIP rendering diagnostic for DSS v3 Fig. 8; Python 3.11 stdlib."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from cat_capacity import BASE, ARCHIVE, read, sample_grid, polyline_distance


def evaluate(c, t):
    value = 0.0
    for a in reversed(c):
        value = value*t+a
    return value


def roots(c, tol):
    """Isolate every real root on [0,1] using derivative partitions."""
    c = list(c)
    while len(c) > 1 and c[-1] == 0:
        c.pop()
    if len(c) == 1:
        return []
    if len(c) == 2:
        t = -c[0]/c[1]
        return [t] if 0 <= t <= 1 else []
    cuts = [0.0] + roots([i*c[i] for i in range(1, len(c))], tol) + [1.0]
    answer = [t for t in cuts if evaluate(c, t) == 0]
    for a, b in zip(cuts, cuts[1:]):
        fa, fb = evaluate(c, a), evaluate(c, b)
        if fa*fb >= 0:
            continue
        while b-a > tol:
            m = (a+b)/2
            fm = evaluate(c, m)
            if fa*fm <= 0:
                b = m
            else:
                a, fa = m, fm
        answer.append((a+b)/2)
    return answer


def pchip(points):
    """Weighted harmonic interior slopes; shape-preserving endpoint slopes."""
    h = [b[0]-a[0] for a, b in zip(points, points[1:])]
    if len(h) < 2 or min(h) <= 0:
        raise ValueError("three increasing abscissae required")
    d = [(b[1]-a[1])/step for a, b, step in zip(points, points[1:], h)]
    def endpoint(h0, h1, d0, d1):
        m = ((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if m*d0 <= 0:
            return 0.0
        return 3*d0 if d0*d1 < 0 and abs(m) > 3*abs(d0) else m
    slopes = [endpoint(h[0], h[1], d[0], d[1])]
    for i in range(1, len(points)-1):
        if d[i-1]*d[i] <= 0:
            slopes.append(0.0)
        else:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
            slopes.append((w1+w2)/(w1/d[i-1]+w2/d[i]))
    slopes.append(endpoint(h[-1], h[-2], d[-1], d[-2]))
    return [(a[0], step, (a[1], step*ma,
             3*(b[1]-a[1])-step*(2*ma+mb),
             2*(a[1]-b[1])+step*(ma+mb)))
            for a, b, step, ma, mb in zip(points, points[1:], h, slopes, slopes[1:])]


def distance(x, y, segments, tol=1e-11):
    best, selected = math.inf, None
    for index, (x0, h, c) in enumerate(segments):
        ya, yb = c[0], evaluate(c, 1)
        # Shape-preserving PCHIP stays within this bounding rectangle.
        lower = math.hypot(max(x0-x, 0, x-x0-h),
                           max(min(ya, yb)-y, 0, y-max(ya, yb)))
        if lower > best:
            continue
        offset = [c[0]-y, *c[1:]]
        derivative = [i*c[i] for i in range(1, 4)]
        stationary = [0.0]*6
        stationary[0], stationary[1] = h*(x0-x), h*h
        for i, a in enumerate(offset):
            for j, b in enumerate(derivative):
                stationary[i+j] += a*b
        for t in [0.0, 1.0] + roots(stationary, tol):
            value = math.hypot(x0+h*t-x, evaluate(c, t)-y)
            if value < best:
                best, selected = value, index
    return best, selected


def plot_points(p):
    return [(572+(f-.8095)*1461/.0055, 601-(1+math.log10(r))*1744/5)
            for f, r in sample_grid(p)]


def summarize(rows):
    return dict(count=len(rows), outside=sum(r["distance_ps"] > 2 for r in rows),
                max_distance_ps=max(r["distance_ps"] for r in rows),
                continuous_outside=sum(r["continuous_distance_ps"] > 2 for r in rows),
                polyline_outside=sum(r["polyline_distance_ps"] > 2 for r in rows),
                max_convergence_change_ps=max(r["convergence_change_ps"] for r in rows),
                classification_changes=sum(r["classification_changed"] for r in rows))


def calculate():
    vertices = list(csv.DictReader(read(BASE/"vertices.csv", ARCHIVE)))
    baseline = BASE/"sampling.csv"
    previous = {(r["method"], float(r["x"]), float(r["y"])): r
                for r in csv.DictReader(read(baseline,
                    "5f168d8f7ef1240ec8686b470927a3e1b2eefd3df82c324d38398f1572f5e75c"))}
    rows, grids = [], {}
    for p in range(1, 8):
        method = f"cat_{p}"
        points = plot_points(p)
        segments = pchip(points)
        grid = sample_grid(p)
        grids[method] = dict(samples=len(grid), first_positive_f=grid[1][0],
                            first_positive_rate=grid[1][1], placeholder_f=grid[0][0],
                            placeholder_rate=grid[0][1])
        for v in vertices:
            if v["figure"] != "8" or v["method"] != method:
                continue
            x, y = float(v["x"]), float(v["y"])
            coarse, _ = distance(x, y, segments, 1e-9)
            fine, segment = distance(x, y, segments, 1e-11)
            old = previous[method, x, y]
            rows.append(dict(method=method, style="solid" if p % 2 else "dashed",
                             line=int(v["line"]), x=x, y=y, band=int(old["band"]),
                             first_segment=y >= points[1][1], nearest_segment=segment,
                             distance_ps=fine, coarse_distance_ps=coarse,
                             convergence_change_ps=abs(fine-coarse),
                             classification_changed=(fine <= 2) != (coarse <= 2),
                             continuous_distance_ps=float(old["curve_distance_ps"]),
                             polyline_distance_ps=polyline_distance(x, y, points),
                             tolerance_ps=2, passed=fine <= 2))
    if len(rows) != 1259:
        raise ValueError("expected all 1259 figure-8 coordinates")
    inputs = [BASE/"vertices.csv", baseline, Path(__file__).with_name("cat_capacity.py"),
              Path(__file__)]
    result = dict(paper="quant-ph/9706061v3", figure=8, diagnostic_only=True,
                  rule="PCHIP in PS x,y; harmonic internal slopes; one-sided endpoints",
                  grid="F=8095..8150 / 10000; positive rates plus preceding 1e-54 placeholder",
                  units="original PostScript units", tolerance_ps=2,
                  root_tolerances=[1e-9, 1e-11], training_steps=0,
                  selection="one fixed rule for all seven lines; no vertex fitting",
                  inputs={str(p.relative_to(BASE.parents[1])): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in inputs}, grids=grids, overall=summarize(rows),
                  by_method={f"cat_{p}": summarize([r for r in rows if r["method"] == f"cat_{p}"])
                             for p in range(1, 8)},
                  by_style={s: summarize([r for r in rows if r["style"] == s])
                            for s in ("solid", "dashed")},
                  by_first_segment={str(b).lower(): summarize([r for r in rows if r["first_segment"] == b])
                                    for b in (True, False)},
                  by_band={str(b): summarize([r for r in rows if r["band"] == b]) for b in range(4)},
                  explains_all=all(r["passed"] for r in rows),
                  original_criterion="continuous remains 1014/1259; Note 36 discrepancy unchanged")
    return result, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="metrics JSON filename")
    args = parser.parse_args()
    result, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
