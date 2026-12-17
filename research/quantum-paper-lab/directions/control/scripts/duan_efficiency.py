#!/usr/bin/env python3
"""Duan–Kimble print precision and eta interval analysis (stdlib only)."""
import argparse
import csv
import json
import math
from pathlib import Path

CASES = [
    {"n": 10, "m": 50, "eta": 0.70, "p_text": 0.018, "p_tol": 0.0005,
     "trials": 56, "trials_tol": 0.5, "time_ms": 1.0},
    {"n": 5, "m": 10, "eta": 0.20, "p_text": 0.00019, "p_tol": 0.000005,
     "trials": 5400, "trials_tol": 50, "time_ms": 20.0},
]


def falling(x, n):
    return math.prod(range(x - n + 1, x + 1))


def analyze(case):
    n, m, eta = case["n"], case["m"], case["eta"]
    denom = (2 * m) ** n
    # Exact number of path assignments with k occupied horizontal and n-k vertical paths.
    counts = [math.comb(n, k) * falling(m, k) * falling(m, n-k)
              if k <= m and n-k <= m else 0 for k in range(n + 1)]
    scale = eta ** n / denom
    dist = [c * scale for c in counts]
    coeff_distinct_all = sum(counts) / denom
    coeff_distinct_ent = sum(counts[1:-1]) / denom
    coeff_paper_ent = falling(2 * m, n) / denom * (1 - 2 / (2 ** n))
    models = {
        "paper_formula": coeff_paper_ent,
        "direct_occupancy_entangled": coeff_distinct_ent,
        "occupancy_including_separable_endpoints": coeff_distinct_all,
    }
    p_interval = (case["p_text"] - case["p_tol"],
                  case["p_text"] + case["p_tol"])
    tlo, thi = case["trials"] - case["trials_tol"], case["trials"] + case["trials_tol"]
    trial_p_interval = (1 / thi, 1 / tlo)
    accepted_p = (max(p_interval[0], trial_p_interval[0]),
                  min(p_interval[1], trial_p_interval[1]))
    out_models = {}
    for name, coeff in models.items():
        p = coeff * eta ** n
        trials = 1 / p
        interval = None
        if accepted_p[0] <= accepted_p[1]:
            interval = ((accepted_p[0] / coeff) ** (1 / n),
                        (accepted_p[1] / coeff) ** (1 / n))
        out_models[name] = {
            "coefficient": coeff, "p_at_nominal_eta": p,
            "delta_p_from_text": p - case["p_text"],
            "p_within_original_tolerance": abs(p - case["p_text"]) <= case["p_tol"],
            "mean_trials": trials, "delta_trials_from_text": trials - case["trials"],
            "trials_within_original_tolerance": abs(trials-case["trials"]) <= case["trials_tol"],
            "strict_eta_interval_from_joint_rounding": interval,
            "nominal_eta_distance": (max(interval[0]-eta, eta-interval[1], 0)
                                     if interval else None),
        }
    return {
        **case,
        "original_rounding_probability_interval": p_interval,
        "inverse_mean_rounding_probability_interval": trial_p_interval,
        "joint_probability_interval": accepted_p if accepted_p[0] <= accepted_p[1] else None,
        "k_distribution_direct_occupancy": [
            {"k_horizontal": k, "assignment_count": counts[k],
             "probability_at_nominal_eta": dist[k]} for k in range(n+1)],
        "probability_all_occupancy_events": sum(dist),
        "probability_separable_endpoints": dist[0] + dist[-1],
        "models": out_models,
        "pulse_ns_from_printed_probability": case["time_ms"] * 1e6 * case["p_text"] / m,
        "pulse_ns_from_printed_mean": case["time_ms"] * 1e6 / (m * case["trials"]),
        "common_pulse_with_other_case_test": "approximate scale only; paper gives pulse widths as hundreds of ns, no precision",
        "integer_percent_eta_window": [max(0, eta-.005), min(1, eta+.005)],
        "integer_percent_window_feasible_by_model": {
            name: bool(v["strict_eta_interval_from_joint_rounding"] and
                       max(v["strict_eta_interval_from_joint_rounding"][0], eta-.005) <=
                       min(v["strict_eta_interval_from_joint_rounding"][1], eta+.005))
            for name, v in out_models.items()},
    }


def run():
    rows = [analyze(c) for c in CASES]
    return {"source": "Duan & Kimble, PRL 90, 253601 (2003), pp. 3–4; arXiv:quant-ph/0301164v1",
            "criterion_unchanged": True, "cases": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="metrics JSON path; CSV is written beside it")
    args = parser.parse_args()
    path = Path(args.output)
    result = run()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n")
    csv_path = path.with_name("comparison.csv")
    with csv_path.open("w", newline="") as f:
        fields = ["n", "m", "eta", "model", "p_nominal", "delta_p", "mean_trials",
                  "delta_trials", "eta_interval_low", "eta_interval_high",
                  "distance_to_nominal"]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["cases"]:
            for name, model in row["models"].items():
                interval = model["strict_eta_interval_from_joint_rounding"] or ["", ""]
                writer.writerow({"n": row["n"], "m": row["m"], "eta": row["eta"],
                    "model": name, "p_nominal": model["p_at_nominal_eta"],
                    "delta_p": model["delta_p_from_text"], "mean_trials": model["mean_trials"],
                    "delta_trials": model["delta_trials_from_text"],
                    "eta_interval_low": interval[0], "eta_interval_high": interval[1],
                    "distance_to_nominal": model["nominal_eta_distance"]})
    print(f"wrote {path} and {csv_path}")


if __name__ == "__main__":
    main()
