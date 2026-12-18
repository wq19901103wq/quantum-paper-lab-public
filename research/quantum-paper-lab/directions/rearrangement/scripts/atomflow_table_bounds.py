#!/usr/bin/env python3
"""Bounds for whether AtomFlow's public five timings could be a subset of Table I."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

ARCHIVE = (
    Path(__file__).resolve().parents[1] / "results/atomflow-queue-20261216/metrics.json"
)
KNOWN = tuple(json.loads(ARCHIVE.read_text())["public_table"]["raw"]["total_ms"])
if len(KNOWN) != 5 or any(v != round(v, 1) for v in KNOWN):
    raise ValueError("Expected five recorded timings in tenths of ms")
PAPER_MEAN, PAPER_SD, N = 25.3, 0.2, 10


def summarize(values, sample=False):
    mean = sum(values) / len(values)
    ss = sum((x - mean) ** 2 for x in values)
    return mean, math.sqrt(ss / (len(values) - int(sample)))


def continuous_bounds(mean):
    # Minimum SS uses five equal unknowns; maximum is unbounded continuously.
    s = sum(KNOWN)
    unknown_mean = (N * mean - s) / 5
    full = KNOWN + (unknown_mean,) * 5
    return unknown_mean, sum((x - mean) ** 2 for x in full)


def enumerate_grid():
    # Half-unit print windows: mean [25.25,25.35), SD [0.15,0.25).
    # In tenths, total sum is 2525..2534; SD's upper bound limits each
    # observation to within 0.80 ms (8 ticks) of the mean.
    known = tuple(round(v * 10) for v in KNOWN)
    found = {kind: [] for kind in ("population", "sample")}
    for xs in itertools.combinations_with_replacement(range(244, 263), 5):
        vals = known + xs
        total = sum(vals)
        if not 2525 <= total <= 2534:
            continue
        ss_num = 10 * sum(x * x for x in vals) - total * total
        for kind, den in (("population", 10), ("sample", 9)):
            # In ms², variance is ss_num/(1000*den); enforce 0.15 <= SD < 0.25.
            if 45 * den <= 2 * ss_num < 125 * den:
                found[kind].append(xs)
    return found


def run():
    mean, sd_pop = summarize(KNOWN)
    # For each convention, minimal achievable standard deviation at a mean.
    exact = {}
    for kind, den in (("population", 10), ("sample", 9)):
        u, ss = continuous_bounds(PAPER_MEAN)
        exact[kind] = {
            "missing_mean_ms": u,
            "minimum_sd_ms": math.sqrt(ss / den),
            "paper_center_feasible": ss <= den * PAPER_SD**2,
        }
    # Minimum variance can satisfy the printed SD window only for these means.
    feasible_mean_ranges = {}
    for kind, den in (("population", 10), ("sample", 9)):
        # Exact quadratic boundary where minimum SD is strictly below 0.25 ms.
        # Report interval clipped to the printed mean window.
        # SS_min(m)=sum known deviations² + (sum known - 5m)²/5.
        # Solve SS_min < den * 0.25².
        sk = sum(KNOWN)
        center = sk / 5
        base = sum((x - center) ** 2 for x in KNOWN)
        radius = math.sqrt(max(0.0, (den * 0.25**2 - base) / 10))
        lo, hi = max(25.25, center - radius), min(25.35, center + radius)
        feasible_mean_ranges[kind] = [lo, hi] if lo < hi else None
    grid = enumerate_grid()
    grid_summary = {}
    for kind, tuples in grid.items():
        grid_summary[kind] = {
            "count": len(tuples),
            "min_missing_ms": [min(x[i] for x in tuples) / 10 for i in range(5)]
            if tuples
            else None,
            "max_missing_ms": [max(x[i] for x in tuples) / 10 for i in range(5)]
            if tuples
            else None,
            "lexicographic_examples_ms": [
                [v / 10 for v in x] for x in (tuples[:2] + tuples[-2:])
            ],
        }
    result = {
        "scope": "mathematical subset hypothesis only; no pooling or imputation",
        "public_five_ms": list(KNOWN),
        "public_five_mean_ms": mean,
        "public_five_population_sd_ms": sd_pop,
        "public_five_sample_sd_ms": summarize(KNOWN, sample=True)[1],
        "paper_table_i_printed_ms": {"mean": PAPER_MEAN, "sd": PAPER_SD, "n": N},
        "exact_center_continuous_minimum": exact,
        "half_unit_windows": {
            "mean_ms": [25.25, 25.35],
            "sd_ms": [0.15, 0.25],
            "upper_open": True,
            "minimum_variance_feasible_mean_ms": feasible_mean_ranges,
        },
        "grid_0_1ms_strict_non_decreasing_completions": grid_summary,
        "grid_boundary_proof": "Mean bound yields total tenths 2525..2534 and mean in [252.5,253.4] tenths. With SD<0.25, each value is within sqrt(10*6.25)<8 tenths of the mean, so unknown ticks must lie in 245..261; enumeration uses the conservative superset 244..262. combinations_with_replacement covers every sorted tuple. Variance is ss_num/(1000*den) ms², where ss_num=10*sum(x²)-sum(x)²; integer bounds implement 0.15<=SD<0.25.",
        "limitations": [
            "No raw ten Table I measurements are available.",
            "Five values may not be the same trial batch as Table I.",
            "Grid counts are conditional mathematical completions, not additional measurements.",
        ],
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = run()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    csv_path = out.with_name("comparison.csv")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("item", "paper_value", "local_value", "difference", "unit"))
        for key, printed in [("mean", PAPER_MEAN), ("population_sd", PAPER_SD)]:
            value = result[f"public_five_{key}_ms"]
            w.writerow((key, printed, f"{value:.9f}", f"{value - printed:.9f}", "ms"))
        w.writerow(
            (
                "sample_sd",
                "not reported",
                f"{result['public_five_sample_sd_ms']:.9f}",
                "",
                "ms",
            )
        )
        w.writerow(
            (
                "grid_population_completions",
                "not reported",
                result["grid_0_1ms_strict_non_decreasing_completions"]["population"][
                    "count"
                ],
                "",
                "tuples",
            )
        )
        w.writerow(
            (
                "grid_sample_completions",
                "not reported",
                result["grid_0_1ms_strict_non_decreasing_completions"]["sample"][
                    "count"
                ],
                "",
                "tuples",
            )
        )


if __name__ == "__main__":
    main()
