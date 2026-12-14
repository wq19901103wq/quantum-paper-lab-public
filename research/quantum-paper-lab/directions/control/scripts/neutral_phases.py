"""Fig. 3D: joint diagnostics on archived nested phase draws, stdlib only."""
import argparse
import csv
import hashlib
import json
import math
import random
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/neutral-gates-20261214"


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def solve(matrix, rhs):
    """Small dense linear system with partial pivoting."""
    a = [list(row)+[v] for row, v in zip(matrix, rhs)]
    n = len(a)
    for j in range(n):
        k = max(range(j, n), key=lambda i: abs(a[i][j]))
        if abs(a[k][j]) < 1e-14:
            return None
        a[j], a[k] = a[k], a[j]
        s = a[j][j]
        a[j] = [v/s for v in a[j]]
        for i in range(n):
            if i != j:
                s = a[i][j]
                a[i] = [v-s*w for v, w in zip(a[i], a[j])]
    return [row[-1] for row in a]


def mixture(points, target, tolerance, budget=100000):
    """Pairwise convex descent; return checked witness/separator, else unknown."""
    outer_lo = [p-t for p, t in zip(target, tolerance)]
    outer_hi = [p+t for p, t in zip(target, tolerance)]
    # Seek a tiny interior margin for rational rechecking; never widen acceptance.
    lo = [p-t*(1-1e-8) for p, t in zip(target, tolerance)]
    hi = [p+t*(1-1e-8) for p, t in zip(target, tolerance)]
    weights = [1/len(points)]*len(points)
    # Caratheodory: an exact target in R^d needs at most d+1 draws.
    # This supplies a sparse nonnegative witness before box-distance fallback.
    for ids in combinations(range(len(points)), min(len(target)+1, len(points))):
        if len(ids) != len(target)+1:
            break
        matrix = [[1.]*len(ids)]+[[points[i][j] for i in ids] for j in range(len(target))]
        w = solve(matrix, [1.]+list(target))
        if w is not None and min(w) >= 0:
            total = math.fsum(w)
            weights = [0.]*len(points)
            for i, v in zip(ids, w):
                weights[i] = v/total
            x = [dot(weights, [p[j] for p in points]) for j in range(len(target))]
            if all(l <= v <= h for l, v, h in zip(lo, x, hi)):
                return dict(status="feasible", weights=weights, value=x, iterations=0)
    for step in range(budget):
        x = [math.fsum(w*p[j] for w, p in zip(weights, points))
             for j in range(len(target))]
        if all(l <= v <= h for l, v, h in zip(lo, x, hi)):
            return dict(status="feasible", weights=weights, value=x, iterations=step)
        normal = [v-min(h, max(l, v)) for v, l, h in zip(x, lo, hi)]
        scores = [dot(normal, p) for p in points]
        box = math.fsum(a*(h if a >= 0 else l) for a, l, h in zip(normal, outer_lo, outer_hi))
        if min(scores)-box > 1e-18:
            scale = max(map(abs, normal))
            normal = [v/scale for v in normal]
            support = min(dot(normal, p) for p in points)
            box = math.fsum(a*(h if a >= 0 else l) for a, l, h in zip(normal, outer_lo, outer_hi))
            return dict(status="infeasible", normal=normal, support_min=support,
                        box_max=box, gap=support-box, iterations=step)
        k = min(range(len(points)), key=lambda i: scores[i])
        away = max((i for i, w in enumerate(weights) if w > 0), key=lambda i: scores[i])
        direction = [p-v for p, v in zip(points[k], points[away])]
        left, right = 0., weights[away]
        for _ in range(60):
            alpha = (left+right)/2
            y = [v+alpha*d for v, d in zip(x, direction)]
            derivative = dot(direction, [v-min(h, max(l, v)) for v, l, h in zip(y, lo, hi)])
            if derivative < 0:
                left = alpha
            else:
                right = alpha
        alpha = (left+right)/2
        weights[away] -= alpha
        weights[k] += alpha
    return dict(status="unknown", iterations=budget)


def bootstrap(points, target, tolerance, repetitions=20000, seed=505054):
    """Resample whole draws, never independently resample the four coordinates."""
    rng = random.Random(seed)
    hits = 0
    for _ in range(repetitions):
        counts = [0]*32
        for _ in range(32):
            counts[rng.randrange(32)] += 1
        mean = [math.fsum(c*p[j] for c, p in zip(counts, points))/32 for j in range(4)]
        hits += all(abs(v-q) <= t for v, q, t in zip(mean, target, tolerance))
    rate = hits/repetitions
    z = 1.959963984540054
    den = 1+z*z/repetitions
    center = (rate+z*z/(2*repetitions))/den
    radius = z*math.sqrt(rate*(1-rate)/repetitions+z*z/(4*repetitions**2))/den
    return dict(seed=seed, repetitions=repetitions, samples=32, hits=hits,
                probability=rate, wilson95=[max(0, center-radius), min(1, center+radius)])


def load():
    data = {m: {} for m in ("printed", "half")}
    with (ARCHIVE/"motion.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            m, n, d = r["model"], int(r["N"]), int(r["draw"])
            if m not in data or n not in range(2, 6) or d not in range(32):
                raise ValueError("unexpected model/N/draw")
            entry = data[m].setdefault(d, {})
            if n in entry or not math.isfinite(float(r["loss"])):
                raise ValueError("duplicate or nonfinite loss")
            entry[n] = float(r["loss"])
    points = {}
    for m in data:
        if set(data[m]) != set(range(32)) or any(set(v) != set(range(2, 6)) for v in data[m].values()):
            raise ValueError("incomplete nested draws")
        points[m] = [[data[m][d][n] for n in range(2, 6)] for d in range(32)]
    curves = {}
    with (ARCHIVE/"curves.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r["panel"] == "D":
                key = (r["model"], r["curve"], int(float(r["x"])))
                if key in curves:
                    raise ValueError("duplicate reference")
                curves[key] = tuple(float(r[k]) for k in ("paper", "tolerance", "value"))
    for m in points:
        for n in range(2, 6):
            for kind in ("moving", "static"):
                p, t, v = curves[m, kind, n]
                if not all(math.isfinite(a) for a in (p, t, v)) or t <= 0:
                    raise ValueError("invalid reference")
            if curves[m, "moving", n][:2] != curves["printed", "moving", n][:2]:
                raise ValueError("reference mismatch")
    return points, curves


def run(output):
    points, curves = load()
    result = dict(scope="archived 32 nested draws only; post-hoc mixtures are not the paper",
                  inputs_sha256={n: hashlib.sha256((ARCHIVE/n).read_bytes()).hexdigest()
                                 for n in ("motion.csv", "curves.csv")}, models={})
    rows = []
    for m, sample in points.items():
        target = [curves[m, "moving", n][0] for n in range(2, 6)]
        tol = [curves[m, "moving", n][1] for n in range(2, 6)]
        mean = [math.fsum(p[j] for p in sample)/32 for j in range(4)]
        hits = [d for d, p in enumerate(sample)
                if all(abs(v-q) <= t for v, q, t in zip(p, target, tol))]
        result["models"][m] = dict(paper=target, tolerance=tol, equal_mean=mean,
            difference=[v-p for v, p in zip(mean, target)],
            mean_pass=[abs(v-p) <= t for v, p, t in zip(mean, target, tol)],
            marginal_hits=[sum(abs(p[j]-target[j]) <= tol[j] for p in sample) for j in range(4)],
            simultaneous_draws=hits, mixture=mixture(sample, target, tol),
            bootstrap=bootstrap(sample, target, tol))
        for j, n in enumerate(range(2, 6)):
            for kind, value in (("moving", mean[j]), ("static", curves[m, "static", n][2])):
                paper, tolerance, _ = curves[m, kind, n]
                rows.append([m, kind, n, paper, value, value-paper, tolerance,
                             abs(value-paper) <= tolerance])
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n", encoding="utf-8")
    with (output.parent/"comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["model", "kind", "N", "paper", "value", "difference", "tolerance", "passed"])
        w.writerows(rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"results/neutral-phases-20261215/metrics.json")
    run(parser.parse_args().output)
