"""Compare Fig. 8 instance-to-instance capacity spread using archived trials."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev, pstdev

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ROOT / "results/fujii-size-20261215/trials.json"
REFERENCE = ROOT / "results/fujii-size-20261215/reference.csv"
TASKS = ("STM", "PC")
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
VS = (1, 2, 5, 10, 25, 50)
SIZES = tuple(range(2, 8))
RMSE_LIMIT = {"STM": 1.25, "PC": 0.50}


def load_reference(path):
    result = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["task", "tau", "v", "n", "paper", "sd"]:
            raise ValueError("unexpected reference.csv header")
        for row in reader:
            key = (row["task"], int(float(row["tau"])), int(row["v"]), int(row["n"]))
            if key in result:
                raise ValueError("duplicate reference row")
            paper, paper_sd = row["paper"].strip(), row["sd"].strip()
            if bool(paper) != bool(paper_sd):
                raise ValueError("paper mean and SD must both be present or missing")
            result[key] = (float(paper), float(paper_sd)) if paper else (None, None)
    expected = {
        (t, tau, v, n) for t in TASKS for tau in TAUS for v in VS for n in SIZES
    }
    if set(result) != expected:
        raise ValueError("reference grid must contain 576 unique points")
    return result


def summarize(trial_path, reference_path):
    data = json.loads(Path(trial_path).read_text(encoding="utf-8"))
    trials = data["trials"]
    grouped = {}
    seen = set()
    for trial in trials:
        n, idx = trial["n"], trial["index"]
        if (n, idx) in seen or idx not in range(20) or n not in SIZES:
            raise ValueError("duplicate or unexpected instance")
        seen.add((n, idx))
        if sorted(row["tau"] for row in trial["rows"]) != list(TAUS):
            raise ValueError("each system must contain eight tau rows")
        for row in trial["rows"]:
            for v in VS:
                for task in TASKS:
                    key = (task, row["tau"], v, n)
                    grouped.setdefault(key, []).append(
                        float(row["V%d" % v][task]["total"])
                    )
    if seen != {(n, i) for n in SIZES for i in range(20)} or any(
        len(x) != 20 for x in grouped.values()
    ):
        raise ValueError("expected exactly 20 archived systems for each size")
    refs = load_reference(reference_path)
    point_rows, curves = [], []
    for key in sorted(refs):
        task, tau, v, n = key
        xs = grouped[key]
        local_mean, local_sd, local_pop_sd = mean(xs), stdev(xs), pstdev(xs)
        paper_mean, paper_sd = refs[key]
        point_rows.append(
            {
                "task": task,
                "tau": tau,
                "v": v,
                "n": n,
                "paper_mean": paper_mean,
                "local_mean": local_mean,
                "mean_delta": None if paper_mean is None else local_mean - paper_mean,
                "paper_sd": paper_sd,
                "local_sample_sd": local_sd,
                "sample_sd_delta": None if paper_sd is None else local_sd - paper_sd,
                "local_population_sd": local_pop_sd,
                "population_sd_delta": None
                if paper_sd is None
                else local_pop_sd - paper_sd,
                "paper_readable": paper_sd is not None,
            }
        )
    for task in TASKS:
        for v in VS:
            for tau in TAUS:
                rowset = [
                    r
                    for r in point_rows
                    if (r["task"], r["v"], r["tau"]) == (task, v, tau)
                ]
                visible = [r for r in rowset if r["paper_mean"] is not None]
                squared = [r["mean_delta"] ** 2 for r in visible]
                # Missing values contribute zero squared error, yielding the most favorable possible six-point RMSE.
                lower_bound = math.sqrt(math.fsum(squared) / 6)
                curves.append(
                    {
                        "task": task,
                        "v": v,
                        "tau": tau,
                        "readable_points": len(visible),
                        "missing_points": 6 - len(visible),
                        "mean_rmse_observed": math.sqrt(
                            math.fsum(squared) / len(squared)
                        )
                        if squared
                        else None,
                        "mean_rmse_best_case_lower_bound": lower_bound,
                        "rmse_limit": RMSE_LIMIT[task],
                        "necessarily_fails_rmse": lower_bound > RMSE_LIMIT[task],
                        "example_deltas": [
                            {
                                "n": r["n"],
                                "paper": r["paper_mean"],
                                "local": r["local_mean"],
                                "delta": r["mean_delta"],
                            }
                            for r in visible
                            if abs(r["mean_delta"]) > RMSE_LIMIT[task]
                        ][:3],
                    }
                )
    readable = [r for r in point_rows if r["paper_sd"] is not None]
    sample_sq = [r["sample_sd_delta"] ** 2 for r in readable]
    pop_sq = [r["population_sd_delta"] ** 2 for r in readable]
    counts = {}
    for task, margin in (("STM", 0.02), ("PC", 0.005)):
        group = [r for r in readable if r["task"] == task]
        ok = sum(
            abs(r["mean_delta"])
            <= 3 * math.hypot(r["local_sample_sd"], r["paper_sd"]) / math.sqrt(20)
            + margin
            for r in group
        )
        counts[task] = f"{ok}/{len(group)}"
    return {
        "paper": "Fujii & Nakajima, arXiv:1602.08159v2, Fig. 8, p.11",
        "paper_reproduced": False,
        "input_trials": Path(trial_path).name,
        "input_reference": Path(reference_path).name,
        "instances_per_point": 20,
        "paper_readable_mean_and_sd_points": len(readable),
        "missing_mean_and_sd_points": 576 - len(readable),
        "primary_sd_denominator": 19,
        "sd_summary": {
            "sample_sd_rmse": math.sqrt(mean(sample_sq)),
            "sample_sd_mean_absolute_delta": mean(
                abs(r["sample_sd_delta"]) for r in readable
            ),
            "sample_sd_mean_delta": mean(r["sample_sd_delta"] for r in readable),
            "population_sd_rmse_sensitivity": math.sqrt(mean(pop_sq)),
            "population_sd_mean_absolute_delta_sensitivity": mean(
                abs(r["population_sd_delta"]) for r in readable
            ),
            "population_sd_mean_delta_sensitivity": mean(
                r["population_sd_delta"] for r in readable
            ),
            "no_sd_tolerance_declared": True,
        },
        "mean_comparison": {
            "previous_pass_counts_unchanged": counts,
            "method": "recalculated from local and figure SDs with original mean tolerances",
        },
        "rmse_lower_bound": {
            "method": "sqrt(sum(readable mean deltas squared)/6); missing points contribute zero",
            "necessarily_failing_curve_count": sum(
                c["necessarily_fails_rmse"] for c in curves
            ),
            "curves": curves,
        },
        "points": point_rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trials", type=Path, default=TRIALS)
    parser.add_argument("--reference", type=Path, default=REFERENCE)
    args = parser.parse_args()
    metrics = summarize(args.trials, args.reference)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = list(metrics["points"][0])
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics["points"])
    print(
        "wrote 576 point comparisons and %d curves"
        % len(metrics["rmse_lower_bound"]["curves"])
    )


if __name__ == "__main__":
    main()
