"""Offline same-setting comparison of Fujii-Nakajima Figs. 5 and 8."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results"
FIG8 = BASE / "fujii-size-20261215"
MIDDLE = BASE / "fujii-middle-20261214"
FIG5 = BASE / "fujii-fig5-20261211/all-couplings"
N = 20
TASKS = ("STM", "PC")
VS = (1, 2, 5, 10, 25, 50)
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
ALLOWANCE = {"STM": (0.10, 0.02), "PC": (0.04, 0.005)}
RMSE_LIMIT = {"STM": 1.10, "PC": 0.35}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def aggregate(values):
    return mean(values), stdev(values)


def run():
    fig8 = read(FIG8 / "trials.json")
    middle = read(MIDDLE / "trials.json")
    mid_paper = read(MIDDLE / "paper.json")
    fig8_ref = {}
    with (FIG8 / "reference.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = (row["task"], float(row["tau"]), int(row["v"]), int(row["n"]))
            fig8_ref[key] = tuple(
                float(row[k]) if row[k] else None for k in ("paper", "sd")
            )
    fig5_trials = read(FIG5 / "trials.json")["trials_by_coupling"]["1"]
    fig5_metric = read(FIG5 / "metrics.json")["results"]["1"]
    fig8_n5 = {t["index"]: t for t in fig8["trials"] if t["n"] == 5}
    mid_by_i = {t["index"]: t for t in middle["trials"]}
    exact_mid = True
    exact_right_couplings = True
    exact_right_values = True
    for i in range(N):
        a, b, c = fig8_n5[i], mid_by_i[i], fig5_trials[i]
        exact_mid &= a["couplings"] == b["couplings"]
        exact_mid &= all(
            next(r for r in a["rows"] if r["tau"] == tau)["V%d" % v][task]["total"]
            == next(r for r in b["rows"] if r["tau"] == tau)["V%d" % v][task]["total"]
            for tau in TAUS
            for v in VS
            for task in TASKS
        )
        exact_right_couplings &= c["couplings"] == b["couplings"]
        for tau in TAUS:
            r5 = next(r for r in c["rows"] if r["tau"] == tau)
            rm = next(r for r in b["rows"] if r["tau"] == tau)
            exact_right_values &= all(
                r5[task]["total"] == rm["V10"][task]["total"] for task in TASKS
            )

    rows = []
    for task in TASKS:
        for v in VS:
            for tau in TAUS:
                vals = [
                    next(r for r in fig8_n5[i]["rows"] if r["tau"] == tau)["V%d" % v][
                        task
                    ]["total"]
                    for i in range(N)
                ]
                local, local_sd = aggregate(vals)
                p8, sd8 = fig8_ref[(task, float(tau), v, 5)]
                # Fig. 5 middle: published read-off rule, local SD/sqrt(20) + color-read allowance.
                m5 = mid_paper[task]["paper"][VS.index(v)][TAUS.index(tau) + 3]
                a5, a8 = ALLOWANCE[task]
                t5 = 3 * local_sd / math.sqrt(N) + a5
                t8 = (
                    3 * math.sqrt((sd8**2 + local_sd**2) / N) + a8
                    if p8 is not None
                    else None
                )
                overlap = p8 is not None and abs(m5 - p8) <= t5 + t8
                both = (
                    p8 is not None and abs(local - m5) <= t5 and abs(local - p8) <= t8
                )
                rows.append(
                    {
                        "comparison": "fig5_middle_vs_fig8_N5",
                        "task": task,
                        "tau": tau,
                        "v": v,
                        "fig5_paper": m5,
                        "fig8_paper": p8,
                        "fig8_paper_sd": sd8,
                        "local_mean": local,
                        "local_sd": local_sd,
                        "delta_fig5": local - m5,
                        "delta_fig8": local - p8 if p8 is not None else None,
                        "tol_fig5": t5,
                        "tol_fig8": t8,
                        "bands_overlap": overlap,
                        "local_passes_both": both,
                        "fig8_marker_missing": p8 is None,
                    }
                )

    # Fig. 5 right J/Delta=1 is directly aligned at V=10 and eight shared tau values.
    for task in TASKS:
        for tau in TAUS:
            point = next(p for p in fig5_metric[task]["points"] if p["tau"] == tau)
            m5, sd5 = point["paper"], point["paper_sd"]
            vals = [
                next(r for r in fig8_n5[i]["rows"] if r["tau"] == tau)["V10"][task][
                    "total"
                ]
                for i in range(N)
            ]
            local, local_sd = aggregate(vals)
            p8, sd8 = fig8_ref[(task, float(tau), 10, 5)]
            a5, a8 = ALLOWANCE[task]
            t5 = 3 * math.hypot(sd5, local_sd) / math.sqrt(N) + a5
            t8 = (
                3 * math.sqrt((sd8**2 + local_sd**2) / N) + a8
                if p8 is not None
                else None
            )
            rows.append(
                {
                    "comparison": "fig5_right_J1_V10_vs_fig8_N5",
                    "task": task,
                    "tau": tau,
                    "v": 10,
                    "fig5_paper": m5,
                    "fig8_paper": p8,
                    "fig8_paper_sd": sd8,
                    "local_mean": local,
                    "local_sd": local_sd,
                    "delta_fig5": local - m5,
                    "delta_fig8": local - p8 if p8 is not None else None,
                    "tol_fig5": t5,
                    "tol_fig8": t8,
                    "bands_overlap": p8 is not None and abs(m5 - p8) <= t5 + t8,
                    "local_passes_both": p8 is not None
                    and abs(local - m5) <= t5
                    and abs(local - p8) <= t8,
                    "fig8_marker_missing": p8 is None,
                }
            )

    summaries = {}
    for comp in ("fig5_middle_vs_fig8_N5", "fig5_right_J1_V10_vs_fig8_N5"):
        for task in TASKS:
            subset = [r for r in rows if r["comparison"] == comp and r["task"] == task]
            readable = [r for r in subset if not r["fig8_marker_missing"]]
            differences = [r["fig5_paper"] - r["fig8_paper"] for r in readable]
            summaries[comp + ":" + task] = {
                "points": len(subset),
                "readable_fig8_points": len(readable),
                "missing_fig8_markers": len(subset) - len(readable),
                "interval_overlap": sum(r["bands_overlap"] for r in readable),
                "same_local_mean_passes_both": sum(
                    r["local_passes_both"] for r in readable
                ),
                "figure_difference_mean": mean(differences) if differences else None,
                "figure_difference_rmse": math.sqrt(mean(x * x for x in differences))
                if differences
                else None,
                "local_minus_fig5_mean": mean(r["delta_fig5"] for r in readable)
                if readable
                else None,
                "local_minus_fig8_mean": mean(r["delta_fig8"] for r in readable)
                if readable
                else None,
                "local_minus_fig5_rmse": math.sqrt(
                    mean(r["delta_fig5"] ** 2 for r in readable)
                )
                if readable
                else None,
                "local_minus_fig8_rmse": math.sqrt(
                    mean(r["delta_fig8"] ** 2 for r in readable)
                )
                if readable
                else None,
            }
    return {
        "source": "Fujii and Nakajima, arXiv:1602.08159v2, Fig. 5 p.8 and Fig. 8 p.11",
        "protocol": {
            "model": "five-spin fully connected transverse-field Ising; J/Delta=1, h/Delta=0.5; XX couplings iid uniform[-0.5,0.5]",
            "metric": "STM/PC capacity sum d=0..500 of test r2(d)-r2(500), same original definition",
            "budget": "washout/train/test=1000/3000/1000; 20 systems; no retraining",
            "fig5_middle_tolerance": "3*local sample SD/sqrt(20) + 0.10 STM or 0.04 PC",
            "fig5_right_and_fig8_tolerance": "3*sqrt((paper SD^2+local sample SD^2)/20) + 0.02 STM or 0.005 PC for Fig.8; Fig.5 right uses its paper SD and Fig.5 allowance",
            "fig8_size_rmse_limit": RMSE_LIMIT,
            "point_selection": "all common tauDelta=1..128; Fig.5 middle all six V; Fig.5 right V=10 only",
        },
        "data_identity": {
            "fig8_N5_equals_fig5_middle_instances_and_values": bool(exact_mid),
            "fig5_right_J1_couplings_equal_fig5_middle": bool(exact_right_couplings),
            "fig5_right_J1_V10_capacity_values_equal_fig8_N5": bool(exact_right_values),
            "instances": N,
            "matched_fig5_right_points_per_task": len(TAUS),
        },
        "summaries": summaries,
        "point_rows": len(rows),
        "missing_fig8_markers_preserved": sum(r["fig8_marker_missing"] for r in rows),
    }, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result, rows = run()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    columns = [
        "comparison",
        "task",
        "tau",
        "v",
        "fig5_paper",
        "fig8_paper",
        "fig8_paper_sd",
        "local_mean",
        "local_sd",
        "delta_fig5",
        "delta_fig8",
        "tol_fig5",
        "tol_fig8",
        "bands_overlap",
        "local_passes_both",
        "fig8_marker_missing",
    ]
    with out.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
