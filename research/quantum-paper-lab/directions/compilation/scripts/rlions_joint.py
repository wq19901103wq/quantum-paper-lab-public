"""Offline whole-row RLIonS Table II replay; Python 3.11 standard library."""

import argparse
from bisect import bisect_right
import csv
import hashlib
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/rlions-short-20261215/metrics.json"
PAPER = [47.24, 36.28, 14.66, 1.82, 0.71]
N = 5000
TRIALS = 20000
SEED = 20261216


def features(g):
    return [int(g == 0), int(g == 1), int(g == 2), g]


def inverse(a):
    n = len(a)
    m = [list(row) + [float(i == j) for j in range(n)] for i, row in enumerate(a)]
    for i in range(n):
        pivot = max(range(i, n), key=lambda j: abs(m[j][i]))
        m[i], m[pivot] = m[pivot], m[i]
        if abs(m[i][i]) < 1e-12:
            raise ValueError("singular reduced covariance")
        scale = m[i][i]
        m[i] = [x / scale for x in m[i]]
        for j in range(n):
            if j != i:
                scale = m[j][i]
                m[j] = [x - scale * y for x, y in zip(m[j], m[i])]
    return [row[n:] for row in m]


def quadratic(d, inv):
    return math.fsum(d[i] * inv[i][j] * d[j] for i in range(4) for j in range(4))


def moments(problems, repeats=50):
    mean = [0.0] * 4
    cov = [[0.0] * 4 for _ in range(4)]
    for pp in problems:
        den = pp["denominator"]
        pairs = sorted((int(g), c) for g, c in pp["pair_count"].items())
        if (
            type(den) is not int
            or den <= 0
            or any(g < 0 or type(c) is not int or c < 0 for g, c in pairs)
            or sum(c for _, c in pairs) != den
        ):
            raise ValueError("invalid per-problem distribution")
        mu = [math.fsum(c / den * features(g)[i] for g, c in pairs) for i in range(4)]
        for i in range(4):
            mean[i] += repeats * mu[i]
            for j in range(4):
                cov[i][j] += repeats * (
                    math.fsum(
                        c / den * features(g)[i] * features(g)[j] for g, c in pairs
                    )
                    - mu[i] * mu[j]
                )
    return mean, cov


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0, mid - half), min(1, mid + half)]


def sample_row(prepared, rng, repeats=50):
    counts = [0, 0, 0, 0]
    gap_sum = 0
    for gaps, cumulative, den in prepared:
        for _ in range(repeats):
            g = gaps[bisect_right(cumulative, rng.randrange(den))]
            counts[min(g, 3)] += 1
            gap_sum += g
    return counts, gap_sum


def prepare(problems):
    out = []
    for pp in problems:
        pairs = sorted((int(g), c) for g, c in pp["pair_count"].items() if c)
        cumulative = []
        total = 0
        for g, c in pairs:
            total += c
            cumulative.append(total)
        out.append(([g for g, _ in pairs], cumulative, pp["denominator"]))
    return out


def run(source):
    problems = source["per_problem"]
    if (
        len(problems) != 100
        or len({p["problem"] for p in problems}) != 100
        or source["resamples_per_problem"] != 50
        or source["budget_seconds"] != 0.1
    ):
        raise ValueError("incompatible fixed experiment")
    mean, cov = moments(problems)
    inv = inverse(cov)
    # Share tolerances admit only these integer counts. Preserve mean tolerance.
    paper_counts = [2362, 1814, 733, 91]
    distances = [
        (
            quadratic(
                [paper_counts[i] - mean[i] for i in range(3)] + [s - mean[3]], inv
            ),
            s,
        )
        for s in range(3525, 3576)
    ]
    threshold, best_sum = min(distances)
    center_q = quadratic(
        [paper_counts[i] - mean[i] for i in range(3)] + [3550 - mean[3]], inv
    )
    prepared = prepare(problems)
    rng = random.Random(SEED)
    tail = hits = 0
    for _ in range(TRIALS):
        counts, gap_sum = sample_row(prepared, rng)
        d = [counts[i] - mean[i] for i in range(3)] + [gap_sum - mean[3]]
        tail += quadratic(d, inv) >= threshold - 1e-10
        hits += counts == paper_counts and 3525 <= gap_sum <= 3575
    actual = [mean[i] / 50 for i in range(3)] + [(N - sum(mean[:3])) / 50, mean[3] / N]
    cells = [
        dict(
            metric=name,
            paper=p,
            actual=a,
            delta=a - p,
            tolerance=0.005,
            within=abs(a - p) <= 0.005,
        )
        for name, p, a in zip(
            [
                "gap_0_percent",
                "gap_1_percent",
                "gap_2_percent",
                "gap_gt2_percent",
                "average_gap_steps",
            ],
            PAPER,
            actual,
        )
    ]
    return dict(
        scope="archived-data whole-row reanalysis, not training",
        paper_reproduced=False,
        source_metadata=source["metadata"],
        trials=TRIALS,
        seed=SEED,
        problems=100,
        repeats_per_problem=50,
        events_per_row=N,
        comparison=cells,
        matched=sum(c["within"] for c in cells),
        mean_reduced_counts_and_gap_sum=mean,
        covariance_reduced=cov,
        joint=dict(
            statistic="reduced Mahalanobis squared; no chi-square calibration",
            paper_center_distance=center_q,
            tolerance_min_distance=threshold,
            minimizing_gap_sum=best_sum,
            tail_hits=tail,
            probability=tail / TRIALS,
            wilson95=wilson(tail, TRIALS),
            hoeffding95_absolute_error=math.sqrt(math.log(40) / (2 * TRIALS)),
            reject_randomness_only_at_005=wilson(tail, TRIALS)[1] < 0.05,
        ),
        simultaneous_match=dict(
            hits=hits,
            probability=hits / TRIALS,
            wilson95=wilson(hits, TRIALS),
            zero_hits_one_sided95_upper=1 - math.pow(0.05, 1 / TRIALS)
            if hits == 0
            else None,
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = SOURCE.read_bytes()
    metrics = run(json.loads(raw))
    metrics["source"] = str(SOURCE.relative_to(ROOT))
    metrics["source_sha256"] = hashlib.sha256(raw).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with (args.output.parent / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(metrics["comparison"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(metrics["comparison"])

    print(
        json.dumps(
            dict(
                joint=metrics["joint"],
                simultaneous_match=metrics["simultaneous_match"],
                matched=metrics["matched"],
            )
        )
    )


if __name__ == "__main__":
    main()
