#!/usr/bin/env python3
"""Offline paired Fig.4b response; Python standard library only."""
import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

from mot_trajectories import (load_npz, load_paper_curves, verify_pairing,
                              CONDITIONS, GAMMA_MHZ)

G = GAMMA_MHZ
TOL = 0.01


def summary(values):
    return {"mean": statistics.fmean(values),
            "sd": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values), "max": max(values)}


def timing_comparison(local, paper, lag):
    """All available pairs, no endpoint padding; lag delays local labels."""
    points = []
    for name in CONDITIONS:
        for k in range(1, 26):
            j = k - lag
            if 1 <= j <= 25:
                delta = local[name][j-1] - paper[name][k-1]
                points.append({"condition": name, "paper_step": k,
                               "local_step": j, "paper_Gamma": paper[name][k-1],
                               "local_Gamma": local[name][j-1],
                               "delta_Gamma": delta,
                               "unshifted_delta_Gamma":
                                   local[name][k-1] - paper[name][k-1]})
    def aggregate(selected):
        if not selected:
            return None
        return {"count": len(selected),
                "mae_Gamma": statistics.fmean(abs(p["delta_Gamma"]) for p in selected),
                "max_abs_Gamma": max(abs(p["delta_Gamma"]) for p in selected),
                "unshifted_same_points_mae_Gamma": statistics.fmean(
                    abs(p["unshifted_delta_Gamma"]) for p in selected),
                "all_within_tolerance": all(abs(p["delta_Gamma"]) <= TOL for p in selected)}
    missing = [k for k in range(1, 26) if not 1 <= k-lag <= 25]
    return {"lag": lag, "points": points, "all_common": aggregate(points),
            "first14": aggregate([p for p in points if p["paper_step"] <= 14]),
            "step24": aggregate([p for p in points if p["paper_step"] == 24]),
            "step25": aggregate([p for p in points if p["paper_step"] == 25]),
            "missing_paper_steps_per_condition": missing,
            "full_25_step_match": not missing and aggregate(points)["all_within_tolerance"]}


def analyze(stored, paper):
    traces = stored["traces"]
    if (len(traces) != 2 or any(len(group) != 200 for group in traces)
            or any(len(ep) != 25 or any(len(r) != 8 for r in ep)
                   for group in traces for ep in group)):
        raise ValueError("Expected exactly two groups of 200 x 25 x 8")
    if any(not math.isfinite(x) for group in traces for ep in group for row in ep for x in row):
        raise ValueError("Nonfinite trajectory")
    if any(not math.isfinite(x) for name in CONDITIONS for x in paper[name]):
        raise ValueError("Nonfinite paper curve")
    pairing = verify_pairing(traces, stored["seeds"], stored["conditions"], stored["columns"])
    local = {name: [statistics.fmean(-ep[k][2]/G for ep in traces[c])
                    for k in range(25)] for c, name in enumerate(CONDITIONS)}
    rows = []
    cumulative = [0.0]*200
    absolute = [0.0]*200
    paper_cumulative = 0.0
    paper_absolute = 0.0
    for k in range(25):
        jump = 5.0 if k >= 14 else 0.0
        compensation = [a[k][2]-b[k][2] for a, b in zip(*traces)]
        residual = [b[k][4]-a[k][4] for a, b in zip(*traces)]
        if any(not math.isclose(r, jump-a, abs_tol=1e-9)
               for a, r in zip(compensation, residual)):
            raise ValueError("Residual sign or offset identity failed")
        pa = G*(paper["with_shift"][k]-paper["no_shift"][k])
        pr = jump-pa
        if 14 <= k <= 22:
            cumulative = [a+b for a, b in zip(cumulative, residual)]
            absolute = [a+abs(b) for a, b in zip(absolute, residual)]
            paper_cumulative += pr
            paper_absolute += abs(pr)
        row = {"step": k+1}
        for name in CONDITIONS:
            row[name+"_paper_Gamma"] = paper[name][k]
            row[name+"_local_Gamma"] = local[name][k]
            row[name+"_delta_Gamma"] = local[name][k]-paper[name][k]
            ci = CONDITIONS.index(name)
            row[name+"_local_actual_MHz"] = statistics.fmean(ep[k][4] for ep in traces[ci])
            row[name+"_paper_inferred_actual_MHz"] = -G*paper[name][k]+(9 if ci and k >= 14 else 4)
        row.update({
            "paper_difference_Gamma": pa/G,
            "local_difference_Gamma": statistics.fmean(compensation)/G,
            "difference_delta_Gamma": statistics.fmean(compensation)/G-pa/G,
            "paper_compensation_fraction": pa/5,
            "local_compensation_fraction": statistics.fmean(compensation)/5,
            "compensation_delta_fraction": (statistics.fmean(compensation)-pa)/5,
            "compensation_fraction_sd": summary([a/5 for a in compensation])["sd"],
            "paper_residual_MHz": pr,
            "local_residual_MHz": statistics.fmean(residual),
            "residual_delta_MHz": statistics.fmean(residual)-pr,
            "residual_sd_MHz": summary(residual)["sd"],
            "paper_cumulative_15_to_min_step_23_MHz_step": paper_cumulative,
            "local_cumulative_15_to_min_step_23_MHz_step": statistics.fmean(cumulative),
            "cumulative_delta_MHz_step": statistics.fmean(cumulative)-paper_cumulative,
            "no_compensation_residual_MHz": jump,
            "ideal_one_tick_residual_MHz": 5.0 if k == 14 else 0.0,
        })
        rows.append(row)
    primary = {}
    for name in CONDITIONS:
        deltas = [local[name][k]-paper[name][k] for k in range(25)]
        primary[name] = {"count": 25, "mae_Gamma": statistics.fmean(map(abs, deltas)),
                         "max_abs_Gamma": max(map(abs, deltas)),
                         "within_tolerance_count": sum(abs(d) <= TOL for d in deltas)}
    return {
        "scope": "archived simulation response, no new training or environment sampling",
        "source": "https://www.nature.com/articles/s41467-024-52775-8/figures/4",
        "Gamma_MHz": G, "curve_tolerance_Gamma": TOL,
        "curve_difference_tolerance_Gamma": 2*TOL,
        "pairing": pairing, "primary": primary,
        "primary_all_50_points_match": all(v["within_tolerance_count"] == 25 for v in primary.values()),
        "per_step": rows,
        "cumulative_15_to_23": {
            "local_signed_MHz_step": summary(cumulative),
            "paper_signed_MHz_step": paper_cumulative,
            "signed_delta_MHz_step": statistics.fmean(cumulative)-paper_cumulative,
            "local_absolute_MHz_step": summary(absolute),
            "paper_absolute_MHz_step": paper_absolute,
            "no_compensation_MHz_step": 45.0, "ideal_one_tick_MHz_step": 5.0},
        "timing": [timing_comparison(local, paper, lag) for lag in (-1, 0, 1)],
        "paper_loading_optimum_Gamma": {
            "initial": paper["initial_optimum"], "shifted": paper["shifted_optimum"]},
        "limitations": [
            "Digitized paper means, not paired paper episodes; reading tolerance about 0.01 Gamma per curve.",
            "Residual is shifted actual minus unshifted actual; cumulative units MHz step, not a time integral.",
            "Single trained seed; SD describes paired evaluation episodes, not training uncertainty.",
            "Kinematic references do not simulate N, T or reward and are not paper baselines.",
            "A shifted overlap does not recover a missing endpoint or establish a full 25-step match."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parents[1]/"results/mot-fig4b-20261211"
    parser.add_argument("trajectories", nargs="?", type=Path, default=base/"trajectories.npz")
    parser.add_argument("paper_curves", nargs="?", type=Path, default=base/"paper-curves.csv")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    metrics = analyze(load_npz(args.trajectories), load_paper_curves(args.paper_curves))
    metrics["input_sha256"] = {
        "trajectories.npz": hashlib.sha256(args.trajectories.read_bytes()).hexdigest(),
        "paper-curves.csv": hashlib.sha256(args.paper_curves.read_bytes()).hexdigest()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(metrics, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    rows = metrics["per_step"]
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
