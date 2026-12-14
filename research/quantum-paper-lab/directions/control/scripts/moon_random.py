#!/usr/bin/env python3
"""Uniform random-search baseline on the Moon AutoDot mock device.

Local baseline for the author AutoDot v1.0.1 Playground mock device, matching
the paper's random-search baseline: uniform draws over the whole gate-voltage
range with the peak filter retained.  Pure standard-library module, so the
fully runnable part can be executed and checked in an isolated snapshot; the
author's full strategy (Brownian sampling, conditional GPR/GPC, pruning and
the staged investigation) needs the upstream checkout and scientific stack,
which the maintainer provides at integration time.

Rulings fixed from upstream commit
34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7 (mock_device_demo_config.json and
Investigation/Investigation_factory.py:61-99 with
Investigation/condition_functions.py:15-45):

  * one candidate draws 3 gate voltages (x0, x1, x2); every coordinate uses
    random.Random(seed).uniform(-2000.0, 0.0);
  * coordinates 1 and 2 are the two plunger gates used by the investigation;
  * stage-1 peak check (mock_peak_check): x1 and x2 are both strictly inside
    (-1000, 0); otherwise the candidate ends at stage 1 (no peak);
  * on a peak the score is score = 100 / ||(x1, x2) - (-500, -250)|| and a
    zero distance is an error;
  * the decision to enter the high-resolution stage follows the author's
    staged investigation:
      - the first investigation, if it passes, has no history (the default
        False branch), so it ends at stage 2;
      - otherwise the history of peak-passing scores is used: with at most 10
        history scores the cutoff is 0.001; with more than 10 it is
        max(0.001, linear_quantile(history, 0.85));
      - a current score >= cutoff is recorded as stage 3 (high-resolution
        stage), otherwise stage 2;
  * each round resets the history.

The output is a per-round and total side-by-side stage comparison with the
stored full-strategy simulation
(results/moon-autodot-sim-20261209/run-*/metrics.json).  Stage-3 entries count
entries to the mock device's high-resolution investigation stage; they are NOT
the paper's success-image counts.  The paper's device-1 / device-2 reader
counts are listed separately under "paper_reference" and kept distinct, and
paper_reproduced is false.
"""
import argparse
import csv
import json
import math
import random
from pathlib import Path

TARGET = (-500.0, -250.0)
SCORE_SCALE = 100.0
PEAK_LOW, PEAK_HIGH = -1000.0, 0.0
GATE_LOW, GATE_HIGH = -2000.0, 0.0
THEORETICAL_PEAK_FRACTION = 0.25  # (0.5)^2 over the two independent plunger gates

DEFAULT_SEEDS = (424242, 424243, 424244, 424245, 424246)
STAGE_LABELS = {
    0: "0_no_pinch",
    1: "1_no_peak",
    2: "2_poor_region",
    3: "3_nice_region",
}

CONTROL = Path(__file__).resolve().parents[1]
STRATEGY_RESULTS_DIR = CONTROL / "results" / "moon-autodot-sim-20261209"
UPSTREAM_COMMIT = "34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7"
UPSTREAM_TAG = "v1.0.1"
UPSTREAM_ZENODO = "10.5281/zenodo.3966318"

# Paper Fig. 5 expected-time posterior medians and 80% credible intervals, and
# Supplement Table 1 per-round reader counts transcribed in the local
# MOON_SIMULATION_COMPARISON.md.  These are real-device measurement counts and
# are kept separate from local stage counts.
PAPER_REFERENCE = {
    "figure5": {
        "device1": {
            "search_space": "eight gates",
            "expected_hours_median": 2.8,
            "credible_80_percent_hours": [1.9, 7.3],
        },
        "device2": {
            "search_space": "seven gates, V6 fixed at 0 mV",
            "expected_hours_median": 1.1,
            "credible_80_percent_hours": [0.9, 1.6],
        },
    },
    "supplement_table1": {
        "unit": ("number of high-resolution current maps each of three readers "
                 "independently identified as a double quantum dot"),
        "per_round": [
            {"round": 1, "device1_labellers": [7, 8, 7], "device2_labellers": [2, 3, 1]},
            {"round": 2, "device1_labellers": [7, 8, 6], "device2_labellers": [1, 6, 6]},
            {"round": 3, "device1_labellers": [5, 4, 6], "device2_labellers": [0, 4, 2]},
            {"round": 4, "device1_labellers": [5, 11, 10], "device2_labellers": [3, 9, 7]},
            {"round": 5, "device1_labellers": [4, 6, 4], "device2_labellers": [3, 4, 5]},
        ],
    },
    "notes": [
        "paper per-round runs are indexed by device round, not paired with the "
        "local seed-ordered rounds; the local round number only reflects the "
        "seed order",
        ("the mock demo saves no two-dimensional current maps, so the paper "
         "reader counts cannot be compared with local stage entries"),
        ("the random baseline records local stage entries only; it is not a "
         "paper success-image count"),
        "paper Fig. 5 timings require hardware wall-clock and are not reproduced",
    ],
}


def _paper_means():
    """Attach exact reader means to a full copy of the paper-reference block."""
    out = []
    for row in PAPER_REFERENCE["supplement_table1"]["per_round"]:
        merged = dict(row)
        merged["device1_mean"] = sum(row["device1_labellers"]) / len(row["device1_labellers"])
        merged["device2_mean"] = sum(row["device2_labellers"]) / len(row["device2_labellers"])
        out.append(merged)
    dev1 = [sum(r["device1_labellers"]) / len(r["device1_labellers"]) for r in out]
    dev2 = [sum(r["device2_labellers"]) / len(r["device2_labellers"]) for r in out]
    totals = {
        "device1_labellers": [sum(r["device1_labellers"][k] for r in out) for k in range(3)],
        "device2_labellers": [sum(r["device2_labellers"][k] for r in out) for k in range(3)],
        "device1_mean": sum(m for m in dev1) / len(dev1),
        "device2_mean": sum(m for m in dev2) / len(dev2),
    }
    ref = {"figure5": PAPER_REFERENCE["figure5"],
           "notes": PAPER_REFERENCE["notes"],
           "supplement_table1": dict(PAPER_REFERENCE["supplement_table1"],
                                     per_round=out, totals=totals)}
    return ref


def mock_peak_check(x1, x2, low=PEAK_LOW, high=PEAK_HIGH):
    """Author stage-1 condition: both plunger coordinates strictly in (low, high)."""
    return low < x1 < high and low < x2 < high


def score_at(x1, x2, target=TARGET, scale=SCORE_SCALE):
    """Author stage-2 score: scale / distance to the target point."""
    dist = math.hypot(x1 - target[0], x2 - target[1])
    if dist == 0.0:
        raise ValueError("candidate coincides with the target point (%s)" % (target,))
    return scale / dist


def linear_quantile(values, p):
    """NumPy-default ('linear') quantile for a 1-D sample (pure standard library)."""
    if not values:
        raise ValueError("quantile of an empty history")
    if not 0.0 <= p <= 1.0:
        raise ValueError("quantile probability %r out of [0, 1]" % (p,))
    a = sorted(float(v) for v in values)
    n = len(a)
    h = (n - 1) * p
    lo = int(math.floor(h))
    hi = int(math.ceil(h))
    if lo == hi:
        return a[lo]
    return a[lo] + (h - lo) * (a[hi] - a[lo])


def decide_stage(score, history, *, first=False):
    """Return (stage, threshold) for a peak-passing score.

    Only the first investigation lacks prior trials (the author's default
    False branch) and ends at stage 2.  Otherwise the cutoff is 0.001 until
    there are more than 10 peak-passing scores in history, when the linear
    0.85-quantile of the previous scores is used (bounded below by 0.001).
    """
    if first:
        return 2, None
    if len(history) > 10:
        threshold = max(0.001, linear_quantile(history, 0.85))
    else:
        threshold = 0.001
    return (3 if score >= threshold else 2), threshold


def run_round(round_num, seed, iterations=500):
    """One fixed-seed round of 500 uniform candidates on the demo device."""
    if iterations < 1:
        raise ValueError("iterations must be a positive integer")
    rng = random.Random(seed)
    history = []
    trials = []
    stage_counts = {label: 0 for label in STAGE_LABELS.values()}
    peak_passed_count = 0
    for i in range(iterations):
        coords = [rng.uniform(GATE_LOW, GATE_HIGH) for _ in range(3)]
        x1, x2 = coords[1], coords[2]
        peak = mock_peak_check(x1, x2)
        if not peak:
            stage = 1
            distance = None
            score = None
            threshold = None
        else:
            peak_passed_count += 1
            distance = math.hypot(x1 - TARGET[0], x2 - TARGET[1])
            score = score_at(x1, x2)
            stage, threshold = decide_stage(score, history, first=(i == 0))
            history.append(score)
        stage_counts[STAGE_LABELS[stage]] += 1
        trials.append({
            "round": round_num,
            "seed": seed,
            "iteration": i,
            "coord0": coords[0],
            "coord1": coords[1],
            "coord2": coords[2],
            "peak_passed": bool(peak),
            "distance": distance,
            "score": score,
            "threshold": threshold,
            "stage": stage,
        })
    return {
        "round": round_num,
        "seed": seed,
        "iterations": iterations,
        "stage_counts": stage_counts,
        "highres_stage_entries": stage_counts["3_nice_region"],
        "peak_passed": peak_passed_count,
        "peak_expected": iterations * THEORETICAL_PEAK_FRACTION,
        "peak_z_score": ((peak_passed_count - iterations * THEORETICAL_PEAK_FRACTION)
                         / math.sqrt(iterations * THEORETICAL_PEAK_FRACTION
                                     * (1 - THEORETICAL_PEAK_FRACTION))),
        "peak_fraction_observed": peak_passed_count / iterations,
        "trials": trials,
    }


def _aggregate(rounds):
    totals = {
        "round": "total",
        "seed": "all",
        "iterations": sum(r["iterations"] for r in rounds),
        "stage_counts": {label: 0 for label in STAGE_LABELS.values()},
        "highres_stage_entries": 0,
        "peak_passed": 0,
    }
    for r in rounds:
        totals["highres_stage_entries"] += r["highres_stage_entries"]
        totals["peak_passed"] += r["peak_passed"]
        for label in totals["stage_counts"]:
            totals["stage_counts"][label] += r["stage_counts"][label]
    totals["peak_fraction_observed"] = totals["peak_passed"] / totals["iterations"]
    totals["peak_expected"] = totals["iterations"] * THEORETICAL_PEAK_FRACTION
    totals["peak_z_score"] = ((totals["peak_passed"] - totals["peak_expected"])
                              / math.sqrt(totals["iterations"] * THEORETICAL_PEAK_FRACTION
                                          * (1 - THEORETICAL_PEAK_FRACTION)))
    return totals


def load_strategy_metrics(seeds=DEFAULT_SEEDS, results_dir=STRATEGY_RESULTS_DIR):
    """Read the five stored full-strategy metrics.json files (best effort)."""
    rows = []
    for i, seed in enumerate(seeds, start=1):
        path = results_dir / ("run-%d-500-%d" % (i, seed)) / "metrics.json"
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if (data["iterations"] != 500 or sum(data["stage_counts"].values()) != 500
                or data["stage_counts"]["3_nice_region"] != data["highres_stage_entries"]):
            raise ValueError("inconsistent stored round")
        rows.append({
            "round": i,
            "seed": seed,
            "stage_counts": data["stage_counts"],
            "highres_stage_entries": data["highres_stage_entries"],
        })
    return {
        "rows": rows,
        "total": sum(r["highres_stage_entries"] for r in rows),
        "stage_counts": {
            label: sum(r["stage_counts"][label] for r in rows)
            for label in rows[0]["stage_counts"]
        },
    }


def build_comparison(rounds, totals, strat):
    """Rows shared by comparison.csv and metrics.json."""
    rows = []
    for i, r in enumerate([*rounds, totals]):
        other = None if strat is None else (
            strat["rows"][i] if i < len(rounds)
            else {"highres_stage_entries": strat["total"], "stage_counts": strat["stage_counts"]}
        )
        rows.append({
            "round": r["round"], "seed": r["seed"],
            "strategy_highres_stage_entries": other["highres_stage_entries"] if other else None,
            "strategy_stage_counts": other["stage_counts"] if other else None,
            "random_highres_stage_entries": r["highres_stage_entries"],
            "random_stage_counts": r["stage_counts"],
            "random_peak_passed": r["peak_passed"],
            "random_peak_fraction_observed": r["peak_fraction_observed"],
        })
    return rows


def run(iterations=500, seeds=DEFAULT_SEEDS, results_dir=STRATEGY_RESULTS_DIR):
    """Run the five fixed-seed rounds and assemble the full metric document."""
    rounds = [run_round(i, seed, iterations) for i, seed in enumerate(seeds, start=1)]
    totals = _aggregate(rounds)
    strat = load_strategy_metrics(seeds, results_dir) if iterations == 500 else None
    comparison_rows = build_comparison(rounds, totals, strat)
    trials = [t for r in rounds for t in r["trials"]]
    summaries = []
    for r in rounds:
        summaries.append({k: v for k, v in r.items() if k != "trials"})
    paper = _paper_means()
    return {
        "paper_reproduced": False,
        "scope": ("uniform random-search baseline on the author AutoDot v1.0.1 "
                  "mock device; stage counts only, no current maps for labelling"),
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_tag": UPSTREAM_TAG,
        "upstream_zenodo": UPSTREAM_ZENODO,
        "iterations_per_round": iterations,
        "seeds": list(seeds),
        "gate_range": [GATE_LOW, GATE_HIGH],
        "peak_interval": [PEAK_LOW, PEAK_HIGH],
        "target_point": list(TARGET),
        "score_scale": SCORE_SCALE,
        "score_formula": "score = 100 / euclidean distance from (coordinate1, coordinate2) to (-500, -250)",
        "first_investigation_rule": "first investigation, if a peak, ends at stage 2",
        "threshold_rule": ("if len(peak_history) > 10: max(0.001, linear_quantile(history, 0.85)); "
                           "else 0.001; score >= threshold -> stage 3, otherwise stage 2"),
        "theoretical_peak_fraction": THEORETICAL_PEAK_FRACTION,
        "theoretical_peak_note": ("P(peak) = (0.5)^2 because the two plunger coordinates must both "
                                  "fall strictly inside (-1000, 0)"),
        "rounds": summaries,
        "totals": totals,
        "comparison_rows": comparison_rows,
        "strategy_comparison_available": strat is not None,
        "paper_validation_summary": ("same-model random baseline parallel to the stored full-strategy "
                                     "rounds; local stage entries only, not paper success-image counts"),
        "paper_reference": paper,
    }, trials


def write_comparison_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow([
            "round", "seed",
            "strategy_0_no_pinch", "strategy_1_no_peak", "strategy_2_poor_region",
            "strategy_3_nice_region", "strategy_highres_stage_entries",
            "random_0_no_pinch", "random_1_no_peak", "random_2_poor_region",
            "random_3_nice_region", "random_highres_stage_entries",
            "random_peak_passed", "random_peak_fraction_observed",
            "theoretical_peak_fraction",
        ])
        for r in rows:
            s = r["strategy_stage_counts"]
            d = r["random_stage_counts"]
            w.writerow([
                r["round"], r["seed"],
                None if s is None else s["0_no_pinch"],
                None if s is None else s["1_no_peak"],
                None if s is None else s["2_poor_region"],
                None if s is None else s["3_nice_region"],
                r["strategy_highres_stage_entries"],
                d["0_no_pinch"], d["1_no_peak"], d["2_poor_region"], d["3_nice_region"],
                r["random_highres_stage_entries"],
                r["random_peak_passed"], r["random_peak_fraction_observed"],
                THEORETICAL_PEAK_FRACTION,
            ])


def write_trials_csv(path, trials):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["round", "seed", "iteration",
                    "coord0", "coord1", "coord2", "peak_passed",
                    "distance", "score", "threshold", "stage"])
        for t in trials:
            w.writerow([
                t["round"], t["seed"], t["iteration"],
                t["coord0"], t["coord1"], t["coord2"], int(t["peak_passed"]),
                "" if t["distance"] is None else t["distance"],
                "" if t["score"] is None else t["score"],
                "" if t["threshold"] is None else t["threshold"],
                t["stage"],
            ])


def write_outputs(data, trials, metrics_path):
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics = {k: v for k, v in data.items()}
    metrics["trials_csv"] = "trials.csv"
    metrics["comparison_csv"] = "comparison.csv"
    # No NaN / Inf is allowed anywhere in the JSON document.
    metrics_path.write_text(
        json.dumps(metrics, sort_keys=True, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    write_comparison_csv(metrics_path.with_name("comparison.csv"), data["comparison_rows"])
    write_trials_csv(metrics_path.with_name("trials.csv"), trials)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True,
                    help="path to the metrics.json to write")
    args = ap.parse_args(argv)
    data, trials = run()
    if not data["strategy_comparison_available"]:
        ap.error("Missing stored AutoDot rounds")
    write_outputs(data, trials, args.output)
    print(json.dumps(data["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
