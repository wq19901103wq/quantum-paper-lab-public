#!/usr/bin/env python3
"""Exact conditional 0.1 ms grid diagnosis for AtomFlow Table I timings."""

import argparse
import csv
import itertools
import json
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWN = tuple(
    json.loads((ROOT / "results/atomflow-queue-20261216/metrics.json").read_text())[
        "public_table"
    ]["raw"]["total_ms"]
)


def window(center, quantum):
    c, q = F(str(center)), F(str(quantum))
    return c - q / 2, c + q / 2


def summary(full_ticks, ddof):
    n, total = len(full_ticks), sum(full_ticks)
    ss = n * sum(x * x for x in full_ticks) - total * total
    return F(total, 10 * n), F(ss, 100 * n * (n - ddof))


def enumerate_grid(route, ddof):
    known = tuple(int(F(str(x)) * 10) for x in KNOWN)
    # Intersect printed total/rearrangement windows and the specified step window.
    total_w = window(F("25.3"), F("0.1"))
    rearr_w = window(F("22.3"), F("0.1"))
    if route not in ("divide_unrounded", "round_rearrangement_then_divide"):
        raise ValueError(route)
    step_w = window("1.01", "0.01")
    sd_w = window("0.2", "0.1")
    stages = {
        "total_mean": [],
        "rearrangement_mean": [],
        "step_mean": [],
        "joint_sd": [],
    }
    # With population SD < 0.25, each value differs from the mean by <sqrt(9)*.25
    # = .75 ms; the mean window then places every grid value inside 24.4..26.2.
    # The wider inclusive range below is therefore exhaustive. Combinations remove
    # permutation duplicates; all means and variances are tested exactly.
    for xs in itertools.combinations_with_replacement(range(244, 263), 5):
        full = known + xs
        mean, var = summary(full, ddof)
        rearr_mean = mean - 3
        step_mean = (rearr_mean if route == "divide_unrounded" else F("22.3")) / 22
        if not total_w[0] <= mean < total_w[1]:
            continue
        stages["total_mean"].append(xs)
        if not rearr_w[0] <= rearr_mean < rearr_w[1]:
            continue
        stages["rearrangement_mean"].append(xs)
        if not step_w[0] <= step_mean < step_w[1]:
            continue
        stages["step_mean"].append(xs)
        # Avoid irrational square roots: compare variance with exact squared bounds.
        if not sd_w[0] ** 2 <= var < sd_w[1] ** 2:
            continue
        stages["joint_sd"].append(xs)
    return stages


def describe(rows):
    if not rows:
        return {
            "count": 0,
            "range_ms_by_sorted_position": None,
            "nearest_to_printed_total_ms": None,
            "nearest_delta_ms": None,
        }
    near = min(
        rows, key=lambda x: (abs(sum(x) - 5 * 253), sum((v - 253) ** 2 for v in x))
    )
    return {
        "count": len(rows),
        "range_ms_by_sorted_position": [
            [min(x[i] for x in rows) / 10, max(x[i] for x in rows) / 10]
            for i in range(5)
        ],
        "nearest_to_printed_total_ms": [v / 10 for v in near],
        "nearest_delta_ms": [round(v / 10 - 25.3, 1) for v in near],
    }


def run():
    known = [F(str(x)) for x in KNOWN]
    result = {
        "fixed_total_ms": [str(x) for x in known],
        "fixed_rearrangement_ms_total_minus_3": [str(x - 3) for x in known],
        "fixed_step_ms_rearrangement_div_22": [str((x - 3) / 22) for x in known],
        "targets": {
            "total_mean_ms": "25.3±0.2",
            "rearrangement_mean_ms": "22.3±0.2",
            "step_mean_ms": "1.01",
            "SD_ms": "[0.15,0.25)",
            "n": 10,
        },
        "boundary": "All rounded intervals are lower-closed, upper-open. Grid values are exact tenths; SD tested by integer variance against squared rational bounds. Completion tuples are non-decreasing.",
        "routes": {},
        "limitations": [
            "The paper does not provide the ten raw observations.",
            "Counts are conditional completions, not measurements or proof that the five public runs belong to the Table I batch.",
        ],
    }
    for route in ("divide_unrounded", "round_rearrangement_then_divide"):
        result["routes"][route] = {}
        for name, ddof in (("population_sd", 0), ("sample_sd", 1)):
            stages = enumerate_grid(route, ddof)
            result["routes"][route][name] = {
                "retained_by_stage": {
                    stage: len(rows) for stage, rows in stages.items()
                },
                "completion": describe(stages["joint_sd"]),
            }
    result["rounding_order"] = {
        "divide_unrounded": "Compute each rearrangement value from total−3, average, then divide by 22; require the resulting step mean in [1.005,1.015) ms.",
        "round_rearrangement_then_divide": "First constrain rearrangement mean to the displayed 22.3-ms window [22.25,22.35), then divide its displayed center by 22 (=1.013636… ms/step).",
    }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    out = Path(parser.parse_args().output)
    out.parent.mkdir(parents=True, exist_ok=True)
    result = run()
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "route",
                "SD convention",
                "retained",
                "position ranges (ms)",
                "nearest completion (ms)",
                "nearest deltas from 25.3 (ms)",
            )
        )
        for route, modes in result["routes"].items():
            for mode, row in modes.items():
                w.writerow(
                    (
                        route,
                        mode,
                        json.dumps(row["retained_by_stage"]),
                        json.dumps(row["completion"]["range_ms_by_sorted_position"]),
                        json.dumps(row["completion"]["nearest_to_printed_total_ms"]),
                        json.dumps(row["completion"]["nearest_delta_ms"]),
                    )
                )


if __name__ == "__main__":
    main()
