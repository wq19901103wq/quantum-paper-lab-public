#!/usr/bin/env python3
"""Invert endpoint misacceptance needed to match the two Duan–Kimble examples."""

import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

CASES = [
    {
        "n": 10,
        "m": 50,
        "eta": 0.70,
        "p_text": 0.018,
        "p_tol": 0.0005,
        "trials": 56,
        "trials_tol": 0.5,
    },
    {
        "n": 5,
        "m": 10,
        "eta": 0.20,
        "p_text": 0.00019,
        "p_tol": 0.000005,
        "trials": 5400,
        "trials_tol": 50,
    },
]


def falling(x, n):
    return math.prod(range(x - n + 1, x + 1))


def intersect(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return [lo, hi] if lo <= hi else None


def target_probability(case):
    printed = [case["p_text"] - case["p_tol"], case["p_text"] + case["p_tol"]]
    tlo, thi = case["trials"] - case["trials_tol"], case["trials"] + case["trials_tol"]
    reciprocal = [1 / thi, 1 / tlo]
    return {
        "probability_rounding_interval": printed,
        "inverse_trials_rounding_interval": reciprocal,
        "joint_interval": intersect(printed, reciprocal),
    }


def evaluate(case, base, endpoint_coeff, x):
    p = case["eta"] ** case["n"] * (base + x * endpoint_coeff)
    return {
        "x": x,
        "success_probability": p,
        "delta_probability": p - case["p_text"],
        "mean_attempts": 1 / p,
        "delta_attempts": 1 / p - case["trials"],
    }


def analyze(case):
    n, m, eta = case["n"], case["m"], case["eta"]
    denom = (2 * m) ** n
    physical_endpoint_count = falling(m, n)
    printed_endpoint_count, leftover = divmod(falling(2 * m, n), 2**n)
    if leftover:
        raise ValueError("fractional printed path weight; no integer grid")
    direct_counts = [
        math.comb(n, k) * falling(m, k) * falling(m, n - k)
        if k <= m and n - k <= m
        else 0
        for k in range(n + 1)
    ]
    direct_base = sum(direct_counts[1:-1]) / denom
    printed_base = falling(2 * m, n) / denom * (1 - 2 ** (1 - n))
    goal = target_probability(case)
    p_interval = goal["joint_interval"]
    models = {}
    for name, base, endpoint_count in (
        ("printed_formula", printed_base, printed_endpoint_count),
        ("physical_direct_count", direct_base, physical_endpoint_count),
    ):
        endpoint_coeff = 2 * endpoint_count / denom
        x_interval = None
        if p_interval:
            x_interval = intersect(
                [
                    (p_interval[0] / eta**n - base) / endpoint_coeff,
                    (p_interval[1] / eta**n - base) / endpoint_coeff,
                ],
                [0.0, 1.0],
            )
        endpoints = []
        if x_interval:
            for x in x_interval:
                endpoints.append(evaluate(case, base, endpoint_coeff, x))
            mid = sum(x_interval) / 2
            midpoint = evaluate(case, base, endpoint_coeff, mid)
        else:
            midpoint = None
        one_endpoint = None
        if p_interval:
            one_endpoint_interval = intersect(
                [
                    (p_interval[0] / eta**n - base) / (endpoint_coeff / 2),
                    (p_interval[1] / eta**n - base) / (endpoint_coeff / 2),
                ],
                [0.0, 1.0],
            )
            if one_endpoint_interval:
                one_endpoint = {
                    "accepted_endpoint": "h (v is symmetric)",
                    "required_fraction_interval": one_endpoint_interval,
                    "endpoint_fraction_midpoint": sum(one_endpoint_interval) / 2,
                    "returned": evaluate(
                        case, base, endpoint_coeff / 2, sum(one_endpoint_interval) / 2
                    ),
                }
        # Printed path weights are a formal grid, not distinguishable detector records.
        endpoint_count = int(endpoint_count)
        grid = 1 / endpoint_count
        integer_choices = []
        if x_interval:
            for q in sorted(
                {
                    max(0, min(endpoint_count, round(x * endpoint_count)))
                    for x in (x_interval[0], sum(x_interval) / 2, x_interval[1])
                }
            ):
                x = q / endpoint_count
                integer_choices.append(
                    {
                        "accepted_records_per_endpoint": q,
                        "endpoint_record_count": endpoint_count,
                        "common_fraction": x,
                        "returned": evaluate(case, base, endpoint_coeff, x),
                    }
                )
        models[name] = {
            "baseline_coefficient": base,
            "endpoint_path_count_each": int(endpoint_count),
            "endpoint_coefficient_both": endpoint_coeff,
            "baseline_probability": eta**n * base,
            "baseline_mean_attempts": 1 / (eta**n * base),
            "endpoint_misacceptance_fraction_interval": x_interval,
            "endpoint_fraction_at_interval_ends": endpoints,
            "endpoint_fraction_midpoint_return": midpoint,
            "only_one_endpoint": one_endpoint,
            "integer_click_record_grid": grid,
            "nearest_integer_record_returns": integer_choices,
            "true_entangled_fraction_at_midpoint": (
                (eta**n * base) / (eta**n * (base + mid * endpoint_coeff))
                if midpoint
                else None
            ),
            "false_acceptance_cost_at_midpoint": (
                eta**n * mid * endpoint_coeff if midpoint else None
            ),
        }
    return {
        **case,
        **goal,
        "physical_endpoint_path_count_each": physical_endpoint_count,
        "all_direct_assignment_counts_by_horizontal_clicks": direct_counts,
        "separable_endpoint_probability_if_fully_accepted": eta**n
        * 2
        * physical_endpoint_count
        / denom,
        "models": models,
    }


def discrete_grid(cases, model, unordered=False):
    """Smallest common integer-grid fraction, using exact printed decimals."""
    lowers, uppers, counts = [], [], []
    for case in cases:
        n, m = case["n"], case["m"]
        count = case["models"][model]["endpoint_path_count_each"]
        total = falling(2 * m, n)
        scale = Fraction(str(case["eta"])) ** n / (2 * m) ** n
        p, dp, t, dt = (
            Fraction(str(case[k])) for k in ("p_text", "p_tol", "trials", "trials_tol")
        )
        lo, hi = max(p - dp, 1 / (t + dt)), min(p + dp, 1 / (t - dt))
        lowers.append((lo / scale - total + 2 * count) / (2 * count))
        uppers.append((hi / scale - total + 2 * count) / (2 * count))
        counts.append(math.comb(m, n) if unordered else count)
    g = math.gcd(*counts)
    first = math.ceil(g * max(0, *lowers))
    last = math.floor(g * min(1, *uppers))
    if first > last:
        return None
    return dict(
        denominator=g,
        first=first,
        last=last,
        minimum_fraction=first / g,
        counts_at_minimum=[c * first // g for c in counts],
        counts=counts,
    )


def run():
    cases = [analyze(case) for case in CASES]
    common = {}
    for model_name in ("printed_formula", "physical_direct_count"):
        intervals = [
            case["models"][model_name]["endpoint_misacceptance_fraction_interval"]
            for case in cases
        ]
        common[model_name] = (
            intersect(intervals[0], intervals[1]) if all(intervals) else None
        )
    common_backsubstitution = {}
    for model_name, interval in common.items():
        common_backsubstitution[model_name] = None
        if interval:
            probes = [interval[0], sum(interval) / 2, interval[1]]
            common_backsubstitution[model_name] = [
                {
                    "common_x": x,
                    "cases": [
                        {
                            "n": case["n"],
                            "m": case["m"],
                            "returned": evaluate(
                                case,
                                case["models"][model_name]["baseline_coefficient"],
                                case["models"][model_name]["endpoint_coefficient_both"],
                                x,
                            ),
                            "true_entangled_fraction": (
                                case["models"][model_name]["baseline_coefficient"]
                                / (
                                    case["models"][model_name]["baseline_coefficient"]
                                    + x
                                    * case["models"][model_name][
                                        "endpoint_coefficient_both"
                                    ]
                                )
                            ),
                            "false_acceptance_cost": case["eta"] ** case["n"]
                            * x
                            * case["models"][model_name]["endpoint_coefficient_both"],
                        }
                        for case in cases
                    ],
                }
                for x in probes
            ]
    return {
        "source": "Duan & Kimble, PRL 90, 253601 (2003), pp. 3–4; arXiv:quant-ph/0301164v1",
        "primary_criterion_unchanged": True,
        "endpoint_misacceptance_definition": "same accepted fraction x for both fully separable h-only and v-only endpoints",
        "common_fraction_intervals_across_both_examples": common,
        "shared_path_grids": {name: discrete_grid(cases, name) for name in common},
        "shared_physical_click_sets": discrete_grid(
            cases, "physical_direct_count", True
        ),
        "common_fraction_interval_backsubstitution": common_backsubstitution,
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    result = run()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    csv_path = path.with_name("comparison.csv")
    fields = [
        "n",
        "m",
        "eta",
        "model",
        "baseline_probability",
        "endpoint_x_low",
        "endpoint_x_high",
        "endpoint_x_midpoint",
        "returned_probability",
        "delta_probability",
        "returned_mean_attempts",
        "delta_attempts",
        "true_entangled_fraction",
        "false_acceptance_cost",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for case in result["cases"]:
            for name, model in case["models"].items():
                interval = model["endpoint_misacceptance_fraction_interval"] or ["", ""]
                mid = model["endpoint_fraction_midpoint_return"] or {}
                writer.writerow(
                    {
                        "n": case["n"],
                        "m": case["m"],
                        "eta": case["eta"],
                        "model": name,
                        "baseline_probability": model["baseline_probability"],
                        "endpoint_x_low": interval[0],
                        "endpoint_x_high": interval[1],
                        "endpoint_x_midpoint": mid.get("x", ""),
                        "returned_probability": mid.get("success_probability", ""),
                        "delta_probability": mid.get("delta_probability", ""),
                        "returned_mean_attempts": mid.get("mean_attempts", ""),
                        "delta_attempts": mid.get("delta_attempts", ""),
                        "true_entangled_fraction": model[
                            "true_entangled_fraction_at_midpoint"
                        ]
                        or "",
                        "false_acceptance_cost": model[
                            "false_acceptance_cost_at_midpoint"
                        ]
                        or "",
                    }
                )
    print(f"wrote {path} and {csv_path}")


if __name__ == "__main__":
    main()
