"""Compare Fig. 8 means and error bars under SD and hypothetical SEM readings."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ROOT / "results/fujii-size-20261215/trials.json"
REFERENCE = ROOT / "results/fujii-size-20261215/reference.csv"
TASKS = ("STM", "PC")
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
VS = (1, 2, 5, 10, 25, 50)
SIZES = tuple(range(2, 8))
N_SYSTEMS = 20
RMSE_LIMIT = {"STM": 1.25, "PC": 0.50}
ALLOWANCE = {"STM": 0.02, "PC": 0.005}


def load_reference(path):
    refs = {}
    with open(path, newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["task", "tau", "v", "n", "paper", "sd"]:
            raise ValueError("unexpected reference.csv header")
        for row in reader:
            key = row["task"], int(float(row["tau"])), int(row["v"]), int(row["n"])
            if key in refs:
                raise ValueError("duplicate reference point")
            paper, bar = row["paper"].strip(), row["sd"].strip()
            if bool(paper) != bool(bar):
                raise ValueError("mean and error bar must both be present or missing")
            refs[key] = (float(paper), float(bar)) if paper else (None, None)
    expected = {
        (t, tau, v, n) for t in TASKS for tau in TAUS for v in VS for n in SIZES
    }
    if set(refs) != expected:
        raise ValueError("expected the complete 576 point grid")
    return refs


def summarize(trial_path=TRIALS, reference_path=REFERENCE):
    trials = json.loads(Path(trial_path).read_text(encoding="utf-8"))["trials"]
    grouped, seen = {}, set()
    for trial in trials:
        n, idx = trial["n"], trial["index"]
        if n not in SIZES or idx not in range(N_SYSTEMS) or (n, idx) in seen:
            raise ValueError("duplicate or unexpected system")
        seen.add((n, idx))
        if {r["tau"] for r in trial["rows"]} != set(TAUS):
            raise ValueError("each system must contain all eight tau values")
        for row in trial["rows"]:
            for v in VS:
                for task in TASKS:
                    key = task, row["tau"], v, n
                    grouped.setdefault(key, []).append(
                        float(row[f"V{v}"][task]["total"])
                    )
    if seen != {(n, i) for n in SIZES for i in range(N_SYSTEMS)}:
        raise ValueError("expected 20 systems for each size")
    refs = load_reference(reference_path)
    points = []
    for key in sorted(refs):
        task, tau, v, n = key
        vals = grouped[key]
        if len(vals) != N_SYSTEMS:
            raise ValueError("each point must have 20 systems")
        local_mean, local_sd = mean(vals), stdev(vals)
        paper_mean, bar = refs[key]
        readable = paper_mean is not None
        row = {
            "task": task,
            "tau": tau,
            "v": v,
            "n": n,
            "paper_mean": paper_mean,
            "local_mean": local_mean,
            "mean_delta": local_mean - paper_mean if readable else None,
            "paper_bar": bar,
            "local_sd": local_sd,
            "mean_readable": readable,
        }
        for mode, local_bar in (
            ("sd", local_sd),
            ("sem_hypothesis", local_sd / math.sqrt(N_SYSTEMS)),
        ):
            delta = local_bar - bar if readable else None
            row[f"{mode}_local_bar"] = local_bar
            row[f"{mode}_bar_delta"] = delta
            row[f"{mode}_mean3se_limit"] = (
                3
                * math.hypot(local_bar, bar)
                / (math.sqrt(N_SYSTEMS) if mode == "sd" else 1)
                + ALLOWANCE[task]
                if readable
                else None
            )
            row[f"{mode}_mean_within_3se"] = (
                abs(row["mean_delta"]) <= row[f"{mode}_mean3se_limit"]
                if readable
                else None
            )
        points.append(row)

    summaries, curves = {}, []
    for mode in ("sd", "sem_hypothesis"):
        summaries[mode] = {}
        for task in TASKS:
            rows = [r for r in points if r["task"] == task and r["mean_readable"]]
            ds = [r[f"{mode}_bar_delta"] for r in rows]
            summaries[mode][task] = {
                "readable_points": len(rows),
                "unreadable_points": 288 - len(rows),
                "bar_delta_rmse": math.sqrt(mean(d * d for d in ds)),
                "bar_delta_mae": mean(abs(d) for d in ds),
                "bar_delta_mean": mean(ds),
                "mean_points_within_three_combined_se": sum(
                    r[f"{mode}_mean_within_3se"] for r in rows
                ),
                "mean_points_total": len(rows),
                "mean_pass_rule": (
                    "3*hypot(local SD, figure SD)/sqrt(20)"
                    if mode == "sd"
                    else "3*hypot(local SEM, figure SEM)"
                )
                + " + allowance (STM 0.02, PC 0.005)",
            }
        for task in TASKS:
            for v in VS:
                for tau in TAUS:
                    rowset = [
                        r
                        for r in points
                        if (r["task"], r["v"], r["tau"]) == (task, v, tau)
                    ]
                    visible = [r for r in rowset if r["mean_readable"]]
                    deltas = [r["mean_delta"] for r in visible]
                    rmse = math.sqrt(mean(d * d for d in deltas)) if deltas else None
                    passed_points = sum(r[f"{mode}_mean_within_3se"] for r in visible)
                    passed = (
                        len(visible) == 6
                        and passed_points == 6
                        and rmse <= RMSE_LIMIT[task]
                    )
                    curves.append(
                        {
                            "mode": mode,
                            "task": task,
                            "v": v,
                            "tau": tau,
                            "visible_points": len(visible),
                            "unreadable_points": 6 - len(visible),
                            "points_within_3se": passed_points,
                            "mean_rmse": rmse,
                            "rmse_limit": RMSE_LIMIT[task],
                            "passed_original_curve_rule": passed,
                        }
                    )
    return {
        "paper": "Fujii & Nakajima, arXiv:1602.08159v2, Fig. 8, PDF p.11",
        "whole_paper_reproduced": False,
        "inputs": [Path(trial_path).name, Path(reference_path).name],
        "systems_per_point": N_SYSTEMS,
        "error_bar_modes": {
            "sd": "primary: compare local sample SD (denominator 19) with figure upper-bar length, interpreted as SD",
            "sem_hypothesis": "diagnostic only: interpret figure bar as SEM; compare local SD/sqrt(20) with bar",
        },
        "rmse_scaling_invariant": "Mean RMSE is unchanged. Scaling both bar lengths by 1/sqrt(20) scales bar RMSE by that factor.",
        "mean_rmse_limits": RMSE_LIMIT,
        "summaries": summaries,
        "curve_counts": {
            mode: {
                task: {
                    "passed": sum(
                        c["passed_original_curve_rule"]
                        for c in curves
                        if c["mode"] == mode and c["task"] == task
                    ),
                    "total": 48,
                    "unreadable_curves": sum(
                        c["unreadable_points"] > 0
                        for c in curves
                        if c["mode"] == mode and c["task"] == task
                    ),
                }
                for task in TASKS
            }
            for mode in ("sd", "sem_hypothesis")
        },
        "curves": curves,
        "points": points,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["points"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["points"])
    print(
        "wrote %d grid points and %d curve decisions"
        % (len(result["points"]), len(result["curves"]))
    )


if __name__ == "__main__":
    main()
