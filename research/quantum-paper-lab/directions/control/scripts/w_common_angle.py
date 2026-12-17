"""Common splitter-angle offset diagnostic for Lougovski Figs. 11 and 12."""

import argparse
import csv
import json
import math
from pathlib import Path

from w_reflectivity import (
    CONTROL,
    SOURCE,
    OLD,
    Q,
    TOL,
    evaluate,
    intervals,
    intersect,
    minimum,
)

BASE_ETA = {11: 0.50, 12: 0.55}


def run(output):
    with SOURCE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    rows = [
        r
        for r in rows
        if r["stage"] == "output"
        and r["mode"] == "eq30"
        and r["cut"] == "2+2"
        and r["arm"] == "1"
    ]
    points = [
        {
            "figure": int(r["figure"]),
            "R": float(r["R"]),
            "paper_delta": float(r["paper"]),
        }
        for r in rows
    ]
    with OLD.open(newline="") as f:
        baseline = {
            (int(r["figure"]), float(r["R"])): float(r["constructed_delta"])
            for r in csv.DictReader(f)
            if r["stage"] == "output"
            and r["mode"] == "eq30"
            and r["cut"] == "2+2"
            and r["arm"] == "1"
        }
    keys = {(pt["figure"], pt["R"]) for pt in points}
    if (
        len(points) != 12
        or keys != {(fig, i / 10) for fig in BASE_ETA for i in range(1, 7)}
        or keys != set(baseline)
    ):
        raise ValueError("expected all twelve source and baseline points")
    # Convert each exact eta interval through the monotone angle map, then
    # intersect all twelve constraints in the shared-offset coordinate.
    feasible = [(-math.pi, math.pi)]
    for pt in points:
        theta0 = math.asin(math.sqrt(BASE_ETA[pt["figure"]]))
        branches = [
            (math.asin(math.sqrt(a)) - theta0, math.asin(math.sqrt(b)) - theta0)
            for a, b in intervals(pt["R"], pt["paper_delta"])
        ]
        feasible = intersect(feasible, branches)
    # Both angles must remain in [0, pi/2].
    domain = (
        max(-math.asin(math.sqrt(x)) for x in BASE_ETA.values()),
        min(math.pi / 2 - math.asin(math.sqrt(x)) for x in BASE_ETA.values()),
    )
    feasible = intersect(feasible, [domain])
    candidates = [
        {"label": f"interval_{i}_{where}", "delta": value}
        for i, (lo, hi) in enumerate(feasible, 1)
        for where, value in (("low", lo), ("mid", (lo + hi) / 2), ("high", hi))
    ]
    candidates.append({"label": "baseline_delta_0", "delta": 0.0})
    records = []
    for c in candidates:
        d = c["delta"]
        for pt in points:
            fig = pt["figure"]
            theta = math.asin(math.sqrt(BASE_ETA[fig])) + d
            eta = math.sin(theta) ** 2
            actual, constraint_error, _ = evaluate(pt["R"], eta)
            analytic = minimum(pt["R"], eta)
            if d == 0 and abs(actual - baseline[fig, pt["R"]]) > 1e-12:
                raise ValueError("baseline mismatch")
            records.append(
                {
                    **c,
                    **pt,
                    "theta": theta,
                    "eta": eta,
                    "analytic_delta": analytic,
                    "network_delta": actual,
                    "network_minus_analytic": actual - analytic,
                    "paper_difference": actual - pt["paper_delta"],
                    "within_0_02": abs(actual - pt["paper_delta"]) <= TOL + 1e-12,
                    "input_constraint_error": constraint_error,
                }
            )
    summaries = []
    for c in candidates:
        subset = [r for r in records if r["label"] == c["label"]]
        summaries.append(
            {
                "label": c["label"],
                "delta": c["delta"],
                "points": len(subset),
                "within_tolerance": sum(r["within_0_02"] for r in subset),
                "max_abs_paper_difference": max(
                    abs(r["paper_difference"]) for r in subset
                ),
                "max_network_analytic_difference": max(
                    abs(r["network_minus_analytic"]) for r in subset
                ),
                "max_input_constraint_error": max(
                    r["input_constraint_error"] for r in subset
                ),
            }
        )
    metrics = {
        "task": "joint common splitter-angle offset diagnostic; not paper-condition reproduction",
        "source": str(SOURCE.relative_to(CONTROL)),
        "tolerance": TOL,
        "model": {
            "q": Q,
            "R": "8pr/(3q^2), large-p root",
            "loss": "output arm; power transmission 0.60",
            "normalization": "Eq. (30), per projection",
            "angle_domain": [0, math.pi / 2],
        },
        "baseline": {
            "delta": 0,
            "eta_by_figure": {str(k): v for k, v in BASE_ETA.items()},
        },
        "common_delta_intervals": [{"low": a, "high": b} for a, b in feasible],
        "minimum_absolute_offset": min(
            (0.0 if a <= 0 <= b else min(abs(a), abs(b)) for a, b in feasible),
            default=None,
        ),
        "cases": summaries,
    }
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    fields = list(records[0])
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(
        json.dumps(
            {
                "common_delta_intervals": result["common_delta_intervals"],
                "minimum_absolute_offset": result["minimum_absolute_offset"],
            },
            indent=2,
        )
    )
