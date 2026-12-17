#!/usr/bin/env python3
"""Duan–Kimble geometric waiting times and integer pulse budget (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path

CASES = [
    {
        "n": 10,
        "m": 50,
        "eta": 0.70,
        "paper_mean_attempts": 56,
        "paper_probability": 0.018,
        "paper_total_time_ms": 1.0,
    },
    {
        "n": 5,
        "m": 10,
        "eta": 0.20,
        "paper_mean_attempts": 5400,
        "paper_probability": 0.00019,
        "paper_total_time_ms": 20.0,
    },
]
QUANTILES = (0.50, 0.90, 0.95)


def falling(x, n):
    return 0 if x < n else math.prod(range(x - n + 1, x + 1))


def paper_probability(n, m, eta):
    if 2 * m < n:
        return 0.0
    return eta**n * falling(2 * m, n) / (2 * m) ** n * (1 - 2 ** (1 - n))


def detector_probability(n, m, eta):
    """Exact independent-path occupancy count, excluding k=0 and k=n."""
    assignments = sum(
        math.comb(n, k) * falling(m, k) * falling(m, n - k)
        for k in range(1, n)
        if k <= m and n - k <= m
    )
    return eta**n * assignments / (2 * m) ** n


def waiting_quantile(p, q):
    if not 0 < p <= 1 or not 0 < q < 1:
        raise ValueError("p must be in (0,1], q must be in (0,1)")
    if p == 1:
        return 1
    return math.ceil(math.log1p(-q) / math.log1p(-p))


def optimize_pulses(n, eta):
    """Minimize M/p(M); stop when M/eta**N bounds every later candidate."""
    best = None
    m = (n + 1) // 2
    while True:
        p = paper_probability(n, m, eta)
        cost = m / p
        if best is None or cost < best["expected_pulses"]:
            best = {"m": m, "success_probability": p, "expected_pulses": cost}
        lower_bound = m / eta**n
        if lower_bound >= best["expected_pulses"]:
            break
        m += 1
    return {
        **best,
        "search_stopped_at_m": m,
        "stopping_lower_bound_expected_pulses": lower_bound,
        "optimality_bound": "p(M) <= eta**N; for every later M, M/p(M) >= M/eta**N",
    }


def analyze(case):
    n, m, eta = case["n"], case["m"], case["eta"]
    probs = {
        "paper_formula": paper_probability(n, m, eta),
        "threshold_detector_path_count": detector_probability(n, m, eta),
    }
    models = {}
    for name, p in probs.items():
        models[name] = {
            "success_probability_per_attempt": p,
            "delta_probability_from_paper_print": p - case["paper_probability"],
            "probability_at_least_one_success_by_paper_mean_attempts": -math.expm1(
                case["paper_mean_attempts"] * math.log1p(-p)
            ),
            "waiting_attempt_quantiles": {
                str(int(q * 100)): waiting_quantile(p, q) for q in QUANTILES
            },
        }
    optimum = optimize_pulses(n, eta)
    return {
        **case,
        "models": models,
        "paper_formula_mean_attempts": 1 / probs["paper_formula"],
        "paper_formula_delta_mean_attempts_from_print": 1 / probs["paper_formula"]
        - case["paper_mean_attempts"],
        "integer_m_optimum_using_paper_formula": optimum,
        "optimal_expected_pulses_delta_from_paper_m": optimum["expected_pulses"]
        - m / probs["paper_formula"],
        "optimal_expected_pulses_ratio_to_paper_m": optimum["expected_pulses"]
        / (m / probs["paper_formula"]),
    }


def run():
    return {
        "source": "Duan & Kimble, PRL 90, 253601 (2003), pp. 3–4; local version and formula references in DUAN_COMPARISON.md",
        "scope": "Independent geometric waiting-time and pulse-budget calculation; quantiles and integer M optimization are local inferences, not paper claims.",
        "detector_model": "Exact independent, equiprobable path occupancy count with both separable endpoints excluded, as in results/duan-20261214/metrics.json.",
        "cases": [analyze(case) for case in CASES],
    }


def write_csv(path, result):
    fields = [
        "n",
        "paper_m",
        "eta",
        "paper_probability",
        "paper_mean_attempts",
        "paper_total_time_ms",
        "model",
        "probability",
        "delta_probability",
        "success_by_printed_mean",
        "q50_attempt",
        "q90_attempt",
        "q95_attempt",
        "optimal_m_paper_formula",
        "optimal_expected_pulses",
        "paper_m_expected_pulses",
        "expected_pulse_delta",
        "expected_pulse_ratio",
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for case in result["cases"]:
            opt = case["integer_m_optimum_using_paper_formula"]
            for model_name, model in case["models"].items():
                writer.writerow(
                    {
                        "n": case["n"],
                        "paper_m": case["m"],
                        "eta": case["eta"],
                        "paper_probability": case["paper_probability"],
                        "paper_mean_attempts": case["paper_mean_attempts"],
                        "paper_total_time_ms": case["paper_total_time_ms"],
                        "model": model_name,
                        "probability": model["success_probability_per_attempt"],
                        "delta_probability": model[
                            "delta_probability_from_paper_print"
                        ],
                        "success_by_printed_mean": model[
                            "probability_at_least_one_success_by_paper_mean_attempts"
                        ],
                        "q50_attempt": model["waiting_attempt_quantiles"]["50"],
                        "q90_attempt": model["waiting_attempt_quantiles"]["90"],
                        "q95_attempt": model["waiting_attempt_quantiles"]["95"],
                        "optimal_m_paper_formula": opt["m"],
                        "optimal_expected_pulses": opt["expected_pulses"],
                        "paper_m_expected_pulses": case["m"]
                        / case["models"]["paper_formula"][
                            "success_probability_per_attempt"
                        ],
                        "expected_pulse_delta": case[
                            "optimal_expected_pulses_delta_from_paper_m"
                        ],
                        "expected_pulse_ratio": case[
                            "optimal_expected_pulses_ratio_to_paper_m"
                        ],
                    }
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    result = run()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    csv_path = path.with_name("comparison.csv")
    write_csv(csv_path, result)
    print(f"wrote {path} and {csv_path}")


if __name__ == "__main__":
    main()
