#!/usr/bin/env python3
"""Summarize Fig. 8 capacity gains from the archived paper markers and trials."""

import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/fujii-size-20261215"
VS = (1, 2, 5, 10, 25, 50)
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
NS = tuple(range(2, 8))
TASKS = ("STM", "PC")
ALLOWANCE = {"STM": 0.02, "PC": 0.005}


def interval_direction(low, high):
    return "up" if low > 0 else "down" if high < 0 else "uncertain"


def build():
    refs = {}
    with (ARCHIVE / "reference.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["task", "tau", "v", "n", "paper", "sd"]:
            raise ValueError("unexpected reference.csv header")
        for r in reader:
            key = r["task"], int(float(r["tau"])), int(r["v"]), int(r["n"])
            if key in refs:
                raise ValueError("duplicate reference point")
            refs[key] = (
                (float(r["paper"]), float(r["sd"])) if r["paper"] else (None, None)
            )
    expected = {(t, tau, v, n) for t in TASKS for tau in TAUS for v in VS for n in NS}
    if set(refs) != expected:
        raise ValueError("reference must contain exactly 576 points")

    archive = json.loads((ARCHIVE / "trials.json").read_text(encoding="utf-8"))
    trials = {}
    for trial in archive["trials"]:
        n, idx = trial["n"], trial["index"]
        if n not in NS or idx in trials.setdefault(n, {}):
            raise ValueError("duplicate or unexpected trial")
        trials[n][idx] = {r["tau"]: r for r in trial["rows"]}
        if len(trial["rows"]) != len(TAUS) or set(trials[n][idx]) != set(TAUS):
            raise ValueError("expected one row for each time interval")
    if any(set(trials.get(n, {})) != set(range(20)) for n in NS):
        raise ValueError("need all 20 archived instances per N")

    points = {}
    for task in TASKS:
        for tau in TAUS:
            for v in VS:
                for n in NS:
                    vals = [
                        trials[n][i][tau]["V%d" % v][task]["total"] for i in range(20)
                    ]
                    points[task, tau, v, n] = {
                        "paper": refs[task, tau, v, n][0],
                        "paper_sd": refs[task, tau, v, n][1],
                        "local": mean(vals),
                        "local_sd": stdev(vals),
                    }
    groups = []
    for task in TASKS:
        for tau in TAUS:
            for n in NS:
                p = [points[task, tau, v, n] for v in VS]
                for x in p:
                    x["limit"] = (
                        (
                            3
                            * math.sqrt((x["paper_sd"] ** 2 + x["local_sd"] ** 2) / 20)
                            + ALLOWANCE[task]
                        )
                        if x["paper"] is not None
                        else None
                    )
                complete = all(
                    x["paper"] is not None and x["local"] is not None for x in p
                )
                first, last = p[0], p[-1]
                paper_gain = (
                    last["paper"] - first["paper"]
                    if first["paper"] is not None and last["paper"] is not None
                    else None
                )
                local_gain = last["local"] - first["local"]
                gain_delta = local_gain - paper_gain if paper_gain is not None else None
                bounds = None
                if first["limit"] is not None and last["limit"] is not None:
                    bounds = [
                        local_gain - first["limit"] - last["limit"],
                        local_gain + first["limit"] + last["limit"],
                    ]
                paper_bounds = None
                if first["limit"] is not None and last["limit"] is not None:
                    paper_bounds = (
                        [
                            paper_gain - first["limit"] - last["limit"],
                            paper_gain + first["limit"] + last["limit"],
                        ]
                        if paper_gain is not None
                        else None
                    )
                adj = []
                for i in range(5):
                    a, b = p[i], p[i + 1]
                    paper_d = (
                        b["paper"] - a["paper"]
                        if a["paper"] is not None and b["paper"] is not None
                        else None
                    )
                    local_d = b["local"] - a["local"]
                    tol = (
                        a["limit"] + b["limit"]
                        if a["limit"] is not None and b["limit"] is not None
                        else None
                    )
                    adj.append(
                        {
                            "from_v": VS[i],
                            "to_v": VS[i + 1],
                            "paper_delta": paper_d,
                            "local_delta": local_d,
                            "delta_difference": local_d - paper_d
                            if paper_d is not None
                            else None,
                            "paper_direction": (
                                "up"
                                if paper_d > 0
                                else "down"
                                if paper_d < 0
                                else "tie"
                            )
                            if paper_d is not None
                            else None,
                            "local_direction": "up"
                            if local_d > 0
                            else "down"
                            if local_d < 0
                            else "tie",
                            "paper_robust": interval_direction(
                                paper_d - tol, paper_d + tol
                            )
                            if paper_d is not None
                            else None,
                            "local_robust": interval_direction(
                                local_d - tol, local_d + tol
                            )
                            if tol is not None
                            else None,
                        }
                    )

                def maxima(field):
                    known = [
                        (VS[i], x[field])
                        for i, x in enumerate(p)
                        if x[field] is not None
                    ]
                    top = max(v for _, v in known)
                    return [
                        v
                        for v, value in known
                        if math.isclose(value, top, rel_tol=0, abs_tol=1e-12)
                    ]

                paper_max = maxima("paper")
                local_max = maxima("local")
                paper_candidates = []
                local_candidates = []
                for i, x in enumerate(p):
                    if x["limit"] is None:
                        continue
                    if x["paper"] + x["limit"] >= max(
                        y["paper"] - y["limit"] for y in p if y["paper"] is not None
                    ):
                        paper_candidates.append(VS[i])
                    if x["local"] + x["limit"] >= max(
                        y["local"] - y["limit"]
                        for y in p
                        if y["local"] is not None and y["limit"] is not None
                    ):
                        local_candidates.append(VS[i])
                groups.append(
                    {
                        "task": task,
                        "tau": tau,
                        "n": n,
                        "status": "complete" if complete else "partial",
                        "paper_gain": paper_gain,
                        "local_gain": local_gain,
                        "gain_difference": gain_delta,
                        "paper_gain_direction": (
                            "up"
                            if paper_gain > 0
                            else "down"
                            if paper_gain < 0
                            else "tie"
                        )
                        if paper_gain is not None
                        else None,
                        "local_gain_direction": "up"
                        if local_gain > 0
                        else "down"
                        if local_gain < 0
                        else "tie",
                        "paper_gain_robust": interval_direction(*paper_bounds)
                        if paper_bounds
                        else None,
                        "local_gain_interval": bounds,
                        "local_gain_robust": interval_direction(*bounds)
                        if bounds
                        else None,
                        "adjacent": adj,
                        "paper_max_v": paper_max,
                        "local_max_v": local_max,
                        "paper_max_candidates": paper_candidates,
                        "local_max_candidates": local_candidates,
                    }
                )
    return points, groups


def paired_summary(groups, task):
    selected = [g for g in groups if g["task"] == task]
    full = [g for g in selected if g["status"] == "complete"]
    pairs = [a for g in selected for a in g["adjacent"] if a["paper_delta"] is not None]
    return {
        "complete": len(full),
        "matched_adjacent_pairs": len(pairs),
        "mean_gain_difference": mean(g["gain_difference"] for g in full),
        "same_maximum_set": sum(g["paper_max_v"] == g["local_max_v"] for g in full),
        **{
            source: {
                "mean_gain": mean(g[source + "_gain"] for g in full),
                "gain_directions": dict(
                    Counter(g[source + "_gain_direction"] for g in full)
                ),
                "robust_increase": sum(
                    g[source + "_gain_robust"] == "up" for g in full
                ),
                "tied_maxima": sum(len(g[source + "_max_v"]) > 1 for g in full),
                "adjacent_directions": dict(
                    Counter(a[source + "_direction"] for a in pairs)
                ),
            }
            for source in ["paper", "local"]
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    points, groups = build()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "paper": "arXiv:1602.08159v2 p.11 Fig.8",
        "status": "diagnostic_only",
        "groups_count": len(groups),
        "paired_summary": {task: paired_summary(groups, task) for task in TASKS},
        "complete_groups": sum(g["status"] == "complete" for g in groups),
        "partial_groups": sum(g["status"] == "partial" for g in groups),
        "points": [
            {"task": k[0], "tau": k[1], "v": k[2], "n": k[3], **v}
            for k, v in sorted(points.items())
        ],
        "groups": groups,
    }
    out.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    cols = [
        "task",
        "tau",
        "n",
        "group_status",
        "v",
        "paper",
        "paper_sd",
        "local",
        "local_sd",
        "point_tolerance",
        "local_minus_paper",
        "paper_gain",
        "local_gain",
        "gain_difference",
        "paper_gain_direction",
        "local_gain_direction",
        "local_gain_interval_low",
        "local_gain_interval_high",
        "paper_max_v",
        "local_max_v",
        "paper_max_candidates",
        "local_max_candidates",
    ]
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for g in groups:
            for v in VS:
                x = points[g["task"], g["tau"], v, g["n"]]
                w.writerow(
                    {
                        "task": g["task"],
                        "tau": g["tau"],
                        "n": g["n"],
                        "group_status": g["status"],
                        "v": v,
                        "paper": x["paper"],
                        "paper_sd": x["paper_sd"],
                        "local": x["local"],
                        "local_sd": x["local_sd"],
                        "point_tolerance": x["limit"],
                        "local_minus_paper": x["local"] - x["paper"]
                        if x["paper"] is not None
                        else "",
                        "paper_gain": g["paper_gain"],
                        "local_gain": g["local_gain"],
                        "gain_difference": g["gain_difference"],
                        "paper_gain_direction": g["paper_gain_direction"],
                        "local_gain_direction": g["local_gain_direction"],
                        "local_gain_interval_low": g["local_gain_interval"][0]
                        if g["local_gain_interval"]
                        else "",
                        "local_gain_interval_high": g["local_gain_interval"][1]
                        if g["local_gain_interval"]
                        else "",
                        "paper_max_v": ";".join(map(str, g["paper_max_v"])),
                        "local_max_v": ";".join(map(str, g["local_max_v"])),
                        "paper_max_candidates": ";".join(
                            map(str, g["paper_max_candidates"])
                        ),
                        "local_max_candidates": ";".join(
                            map(str, g["local_max_candidates"])
                        ),
                    }
                )


if __name__ == "__main__":
    main()
