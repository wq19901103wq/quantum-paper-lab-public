"""Conditional global fluctuation diagnostic for GraphQEC S1 thresholds."""

import argparse
from bisect import bisect_right
import csv
import json
import math
import random
from pathlib import Path

from graphqec_d5 import estimate, fit, read
from graphqec_pooled_fit import EXTRA, LIMITS, PAPER, grids

SEED = 20261218
REPLICATES = 2_000
FIT_LIMIT = LIMITS[0]


def hypergeom_cdf(total, first, second):
    """Return exact-support probabilities for first-side errors conditional on total."""
    population = first + second
    lo = max(0, total - second)
    hi = min(total, first)
    mode = min(hi, max(lo, ((total + 1) * (first + 1)) // (population + 2)))
    weights = [0.0] * (hi - lo + 1)
    weights[mode - lo] = 1.0
    for x in range(mode, lo, -1):
        weights[x - 1 - lo] = (
            weights[x - lo]
            * x
            * (second - total + x)
            / ((total - x + 1) * (first - x + 1))
        )
    for x in range(mode, hi):
        weights[x + 1 - lo] = (
            weights[x - lo]
            * (total - x)
            * (first - x)
            / ((x + 1) * (second - total + x + 1))
        )
    norm = math.fsum(weights)
    running = 0.0
    cdf = []
    for weight in weights:
        running += weight / norm
        cdf.append(min(1.0, running))
    cdf[-1] = 1.0
    return lo, cdf


def draw_support(rng, support):
    lo, cdf = support
    return lo + bisect_right(cdf, rng.random())


def threshold(rows):
    fit_rows = []
    for row in rows:
        y, _ = estimate(row["errors"], row["shots"], row["d"])
        fit_rows.append({**row, "y": y, "method": "ConcatMatching"})
    return fit(fit_rows, "y", FIT_LIMIT)["p_th"]


def conditional_diagnostic(
    series, replicates=REPLICATES, seed=SEED, local_key="original"
):
    first = [r for r in series["author"] if r["p"] <= FIT_LIMIT]
    local = [r for r in series[local_key] if r["p"] <= FIT_LIMIT]
    if len(first) != 40 or len(local) != 40:
        raise ValueError("expected the original 40-point threshold window")
    supports = []
    for a, b in zip(first, local):
        if (a["d"], a["p"]) != (b["d"], b["p"]):
            raise ValueError("first-release and local grid mismatch")
        supports.append(
            hypergeom_cdf(a["errors"] + b["errors"], a["shots"], b["shots"])
        )
    observed_a, observed_b = threshold(first), threshold(local)
    observed = observed_b - observed_a
    rng = random.Random(seed)
    diffs = []
    invalid = 0
    extreme = 0
    for _ in range(replicates):
        a_rows, b_rows = [], []
        for a, b, support in zip(first, local, supports):
            ka = draw_support(rng, support)
            total = a["errors"] + b["errors"]
            a_rows.append({**a, "errors": ka})
            b_rows.append({**b, "errors": total - ka})
        try:
            diff = threshold(b_rows) - threshold(a_rows)
        except (ValueError, ZeroDivisionError, OverflowError):
            invalid += 1
            continue
        if not math.isfinite(diff):
            invalid += 1
            continue
        diffs.append(diff)
        extreme += abs(diff) >= abs(observed)
    valid = len(diffs)
    if not valid:
        raise ValueError("no valid fits")
    tail = (extreme + 1) / (valid + 1)
    ordered = sorted(diffs)

    def quantile(q):
        if not ordered:
            return None
        x = q * (valid - 1)
        lo = int(x)
        hi = min(lo + 1, valid - 1)
        return ordered[lo] + (x - lo) * (ordered[hi] - ordered[lo])

    return {
        "seed": seed,
        "requested_replicates": replicates,
        "valid_replicates": valid,
        "invalid_replicates": invalid,
        "observed": {
            "first_release_threshold": observed_a,
            "local_threshold": observed_b,
            "difference_local_minus_first": observed,
        },
        "two_sided_extreme_count": extreme,
        "two_sided_tail_probability_plus_one": tail,
        "monte_carlo_se": math.sqrt(tail * (1 - tail) / (valid + 1)),
        "difference_quantiles": {
            str(q): quantile(q) for q in (0.025, 0.05, 0.5, 0.95, 0.975)
        },
        "model": "same per-cell rate; independent binomial draws for first release and local data, and independent cells; conditional hypergeometric allocation given each cell's combined error total",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replicates", type=int, default=REPLICATES)
    args = parser.parse_args()
    if args.replicates < 2000:
        parser.error("--replicates must be at least 2000")
    series = grids(read(EXTRA))
    diagnostic = conditional_diagnostic(series, args.replicates)
    observed_series = {}
    for name in ("author", "original", "additional", "pooled"):
        observed_series[name] = {
            "threshold_40pt": threshold(
                [r for r in series[name] if r["p"] <= FIT_LIMIT]
            ),
            "delta_from_paper": threshold(
                [r for r in series[name] if r["p"] <= FIT_LIMIT]
            )
            - PAPER,
            "paper_value": PAPER,
        }
    rows = []
    for name, result in observed_series.items():
        rows.append({"series": name, **result})
    result = {
        "paper": "Hu et al., GraphQEC, arXiv:2502.19971v2",
        "metric": "ConcatMatching S1 40-point threshold; S11 parity conversion and S15 fit",
        "fit_window": {"p_max": FIT_LIMIT, "points": 40, "equal_weight": True},
        "observed_thresholds": observed_series,
        "conditional_global_fluctuation": diagnostic,
        "pooled_global_fluctuation": conditional_diagnostic(
            series, args.replicates, local_key="pooled"
        ),
        "additional_batch_context": {
            "d": 7,
            "p": 0.0045,
            "additional_errors": next(
                r["errors"]
                for r in series["additional"]
                if (r["d"], r["p"]) == (7, 0.0045)
            ),
            "additional_shots": next(
                r["shots"]
                for r in series["additional"]
                if (r["d"], r["p"]) == (7, 0.0045)
            ),
            "pooled_errors": next(
                r["errors"] for r in series["pooled"] if (r["d"], r["p"]) == (7, 0.0045)
            ),
            "pooled_shots": next(
                r["shots"] for r in series["pooled"] if (r["d"], r["p"]) == (7, 0.0045)
            ),
        },
        "interpretation_limit": "conditional compatibility diagnostic only; does not establish paper precision or reproduce/retrain the paper method",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
