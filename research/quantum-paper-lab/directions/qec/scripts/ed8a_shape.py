"""Offline whole-curve fixed P mixture; standard library only."""

import argparse
import csv
import hashlib
import heapq
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/ed8a-correlated-20261216"
MODES = ("standard", "correlated", "undecomposed")
INPUTS = [
    DATA / "counts.json",
    DATA / "extended.json",
    ROOT / "results/ed8a-rounds-20261215/metrics.json",
    DATA / "reference.csv",
    DATA / "comparison.csv",
]
EPS = 1e-9


def lepr(p, n):
    return -math.expm1(math.log1p(-2 * p) / n) / 2


def kl(q, p):
    return (q * math.log(q / p) if q else 0) + (
        (1 - q) * math.log((1 - q) / (1 - p)) if q < 1 else 0
    )


def interval(k, n, cells=240, alpha=0.05):
    """Chernoff inversion + union bound: joint coverage >=1-alpha."""
    q = k / n
    threshold = math.log(2 * cells / alpha) / n

    def root(a, b, lower):
        for _ in range(65):
            m = (a + b) / 2
            if (kl(q, m) > threshold) == lower:
                a = m
            else:
                b = m
        return (a + b) / 2

    return (
        root(1e-300, q, True) if k else 0,
        root(q, 1 - 1e-15, False) if k < n else 1,
    )


def load():
    records = []
    for path in INPUTS[:2]:
        records.extend(json.loads(path.read_text())["records"])
    prev = {
        (r["distance"], r["rounds"]): r
        for r in json.loads(INPUTS[2].read_text())["records"]
    }
    values = {}
    for r in records:
        key = r["distance"], r["rounds"]
        n = r["sampling_summary"]["shots"]
        cells = r["cells"]
        assert sum(cells) == n == 200000
        u = r.get("undecomposed")
        if u is None:
            old = prev[key]
            assert old["sampling_summary"] == r["sampling_summary"]
            assert old["standard"]["errors"] == cells[1] + cells[3]
            u = old["undecomposed"]["errors"]
        counts = (cells[1] + cells[3], cells[2] + cells[3], u)
        values[key] = [(k / n, *interval(k, n)) for k in counts]
    assert set(values) == {(d, n) for d in (3, 5, 7, 9) for n in range(1, 21)}
    with INPUTS[3].open(newline="") as f:
        rows = list(csv.DictReader(f))
    with INPUTS[4].open(newline="") as f:
        old = {(int(r["distance"]), int(r["rounds"])): r for r in csv.DictReader(f)}
    points = []
    for r in rows:
        d, n = int(r["distance"]), int(r["rounds"])
        points.append(
            (values[d, n], values[d + 2, n], n, float(r["ratio"]), float(r["bar_half"]))
        )
        r.update(
            distance=d,
            rounds=n,
            paper=float(r.pop("ratio")),
            bar_half=float(r["bar_half"]),
            window_lo=old[d, n]["window_lo"],
            window_hi=old[d, n]["window_hi"],
        )
    assert len(points) == 60
    return values, points, rows


def mix(w, a, i=0):
    return sum(x * p[i] for x, p in zip(w, a))


def ratio(w, p):
    a, b, n, _, _ = p
    return lepr(mix(w, a), n) / lepr(mix(w, b), n)


def score(w, points):
    return max(abs(ratio(w, p) - p[3]) / p[4] for p in points)


def lower(vertices, points, uncertain=False):
    ans = 0.0
    for a, b, n, c, h in points:
        i, j = (1, 2) if uncertain else (0, 0)
        lo = lepr(min(mix(w, a, i) for w in vertices), n) / lepr(
            max(mix(w, b, j) for w in vertices), n
        )
        hi = lepr(max(mix(w, a, j) for w in vertices), n) / lepr(
            min(mix(w, b, i) for w in vertices), n
        )
        ans = max(ans, (lo - c) / h, (c - hi) / h)
    return max(0.0, ans - EPS)


def solve(points, limit=5000, tolerance=0.02):
    vertices = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
    best = min(vertices, key=lambda w: score(w, points))
    upper = score(best, points)
    serial = 0
    heap = [(lower(vertices, points), serial, vertices)]
    visited = 0
    while heap and visited < limit and upper - heap[0][0] > tolerance:
        lb, _, vs = heapq.heappop(heap)
        visited += 1
        w = tuple(sum(v[i] for v in vs) / 3 for i in range(3))
        s = score(w, points)
        if s < upper:
            upper, best = s, w
        i, j = max(
            itertools.combinations(range(3), 2),
            key=lambda ij: sum((vs[ij[0]][k] - vs[ij[1]][k]) ** 2 for k in range(3)),
        )
        middle = tuple((vs[i][k] + vs[j][k]) / 2 for k in range(3))
        for replace in (i, j):
            child = list(vs)
            child[replace] = middle
            bound = lower(child, points)
            if bound <= upper:
                serial += 1
                heapq.heappush(heap, (bound, serial, child))
    return dict(
        lower=min(upper, heap[0][0]) if heap else upper,
        upper=upper,
        weights=best,
        visited=visited,
        tolerance=tolerance,
        numerical_margin=EPS,
        method="triangle monotone interval branch and bound",
    )


def outer_witness(w, values, points, k=1):
    """Construct shared rate at every distance, avoiding independent ratios."""
    chosen = {}
    for n in range(1, 21):
        bands = [
            [lepr(mix(w, values[d, n], 1), n), lepr(mix(w, values[d, n], 2), n)]
            for d in (3, 5, 7, 9)
        ]
        ratios = [
            (max(0, p[3] - k * p[4]), p[3] + k * p[4]) for p in points if p[2] == n
        ]
        for i in (2, 1, 0):
            lo, hi = ratios[i]
            bands[i][0] = max(bands[i][0], lo * bands[i + 1][0])
            bands[i][1] = min(bands[i][1], hi * bands[i + 1][1])
        if any(a > b for a, b in bands):
            return None
        x = sum(bands[0]) / 2
        chosen[f"3,{n}"] = x
        for i, (lo, hi) in enumerate(ratios):
            a = max(bands[i + 1][0], x / hi)
            b = min(bands[i + 1][1], x / lo) if lo else bands[i + 1][1]
            if a > b + 1e-15:
                return None
            x = (a + b) / 2
            chosen[f"{5 + 2 * i},{n}"] = x
    return chosen


def analyze():
    values, points, rows = load()
    optimum = solve(points)
    w = optimum["weights"]
    pure = {}
    for i, m in enumerate(MODES):
        v = tuple(float(i == j) for j in range(3))
        errors = [abs(ratio(v, p) - p[3]) for p in points]
        pure[m] = dict(
            max_half_bars=score(v, points),
            mae=sum(errors) / 60,
            worst_index=max(range(60), key=lambda j: errors[j] / points[j][4]),
        )
    witness = None
    for v in (
        [w]
        + [tuple(float(i == j) for j in range(3)) for i in range(3)]
        + [
            (i / 20, j / 20, (20 - i - j) / 20)
            for i in range(21)
            for j in range(21 - i)
        ]
    ):
        rates = outer_witness(v, values, points)
        if rates is not None:
            witness = dict(weights=v, lepr=rates)
            break
    for r, p in zip(rows, points):
        for i, m in enumerate(MODES):
            v = tuple(float(i == j) for j in range(3))
            r[m] = ratio(v, p)
            r[m + "_delta"] = r[m] - p[3]
        r["mixture"] = ratio(w, p)
        r["delta"] = r["mixture"] - p[3]
        r["half_bars"] = abs(r["delta"]) / p[4]
    worst = sorted(rows, key=lambda r: r["half_bars"], reverse=True)[:5]
    metrics = dict(
        paper_reproduced=False,
        shots=16000000,
        points=60,
        modes=MODES,
        objective="min_w max_60 |LEPR(sum w P_d)/LEPR(sum w P_d+2)-center|/graphical_half_bar",
        optimum=optimum,
        pure=pure,
        decisive_points=worst,
        simultaneous=dict(
            coverage_at_least=0.95,
            marginal_counts=240,
            method="binomial KL Chernoff inversion; Bonferroni over both tails; no independence between decoders",
            k1_excluded=False if witness else None,
            witness=witness,
            simplex_lower_bound=lower([(1, 0, 0), (0, 1, 0), (0, 0, 1)], points, True),
        ),
        inputs={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in INPUTS
        },
    )
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k: metrics[k] for k in ("optimum", "pure")}))
    print("simultaneous k=1 excluded:", metrics["simultaneous"]["k1_excluded"])


if __name__ == "__main__":
    main()
