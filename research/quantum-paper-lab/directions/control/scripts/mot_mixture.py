#!/usr/bin/env python3
"""Common seed-weight feasibility for MOT Fig. 4b paired trajectories.

Stdlib only; reuses mot_trajectories.py readers, checks and detuning units.
"""
import argparse
import csv
import hashlib
import itertools
import json
import statistics
import sys
from pathlib import Path

import mot_trajectories as mt

GAMMA, TOL, GUARD = mt.GAMMA_MHZ, 0.01, 1e-12
CONDS = mt.CONDITIONS
BASE = Path(__file__).resolve().parents[1] / "results/mot-fig4b-20261211"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def range_bound(vals, p):
    """Minimum possible |mean-p| over the coordinate range [min,max]."""
    lo, hi = min(vals), max(vals)
    return max(0.0, p - hi, lo - p), lo, hi


def convex_hull(points):
    pts = sorted(set(points))
    if len(pts) <= 1:
        return pts

    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])

    lo, up = [], []
    for q in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def pair_bound(v1, v2, p1, p2):
    """Valid lower bound on min_w max(|mu1-p1|, |mu2-p2|)."""
    hull = convex_hull(list(zip(v1, v2)))
    normals = [(1.0, 0.0), (0.0, 1.0)]
    if len(hull) >= 2:
        for a, b in zip(hull, hull[1:] + hull[:1]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            if dx or dy:
                normals.append((-dy, dx))
    best, cert = 0.0, None
    for nx, ny in normals:
        scale = abs(nx) + abs(ny)
        proj = [nx*x + ny*y for x, y in hull]
        lo, hi = min(proj), max(proj)
        ntp = nx*p1 + ny*p2
        for val, side, sup in ((lo-ntp, "lower", lo), (ntp-hi, "upper", hi)):
            bnd = val / scale
            if bnd > best:
                best = bnd
                cert = {"normal": [nx, ny], "side": side,
                        "support_projection": sup, "target_projection": ntp,
                        "lower_bound_Gamma": bnd}
    return best, cert


def analyze_constraints(labels, coords, paper, tol=TOL):
    singles = []
    for i, (vals, p) in enumerate(zip(coords, paper)):
        bnd, lo, hi = range_bound(vals, p)
        singles.append((bnd, i, lo, hi))
    sbest = max(singles, key=lambda x: x[0])
    pbest, pidx, pcert, psep = 0.0, None, None, 0
    for i, j in itertools.combinations(range(len(coords)), 2):
        bnd, cert = pair_bound(coords[i], coords[j], paper[i], paper[j])
        psep += bnd > tol + GUARD
        if bnd > pbest:
            pbest, pidx, pcert = bnd, [i, j], cert
    bound = max(sbest[0], pbest)
    out = {
        "constraint_count": len(coords),
        "lower_bound_Gamma": bound,
        "excess_over_0p01_Gamma": max(0.0, bound - TOL),
        "single_coordinate": {
            "lower_bound_Gamma": sbest[0], "constraint": labels[sbest[1]],
            "paper_Gamma": paper[sbest[1]], "seed_min_Gamma": sbest[2],
            "seed_max_Gamma": sbest[3],
            "excess_over_0p01_Gamma": max(0.0, sbest[0] - TOL)},
        "two_coordinate_convex_hull": {
            "pairs_checked": len(coords)*(len(coords)-1)//2,
            "separated_pairs": psep, "lower_bound_Gamma": pbest,
            "pair": [labels[k] for k in pidx] if pidx else None,
            "certificate": pcert,
            "strictly_stronger_than_single": pbest > sbest[0] + GUARD},
    }
    if bound > tol + GUARD:
        out["status"] = "infeasible_certified"
        out["certificate_kind"] = ("two_coordinate_convex_hull"
            if pbest > sbest[0] + GUARD else "single_coordinate")
        return out
    n = len(coords[0])
    mu = [statistics.fmean(v) for v in coords]
    best = (max(abs(m-p) for m, p in zip(mu, paper)), "uniform", None, mu)
    for s in range(n):
        err = max(abs(v[s]-p) for v, p in zip(coords, paper))
        if err < best[0]:
            best = (err, "single_seed", s, [v[s] for v in coords])
    if best[0] <= tol + GUARD:
        out["status"] = "feasible_witness"
        out["witness"] = {"kind": best[1], "seed": best[2],
            "weights": "1/200 each" if best[1] == "uniform"
                       else "1 at seed, 0 elsewhere",
            "max_abs_error_Gamma": best[0], "means_Gamma": best[3]}
    else:
        out["status"] = "undecided"
        out["note"] = "No certificate or simple witness; not claimed infeasible."
    return out


def pre_jump_check(red, paper, n):
    rows = []
    for k in range(15):
        same = all(red[0][s][k] == red[1][s][k] for s in range(n))
        v = [red[0][s][k] for s in range(n)]
        p0, p1 = paper["no_shift"][k], paper["with_shift"][k]
        ilo, ihi = max(p0-TOL, p1-TOL), min(p0+TOL, p1+TOL)
        lo, hi = min(v), max(v)
        gap = max(0.0, ilo-hi, lo-ihi)
        rows.append({
            "step": k+1, "commands_identical": same,
            "all_seed_values_identical": lo == hi,
            "paper_no_shift": p0, "paper_with_shift": p1,
            "intersection_low": ilo, "intersection_high": ihi,
            "seed_min": lo, "seed_max": hi, "range_gap_Gamma": gap,
            "compatible": (ihi >= ilo - GUARD) and gap <= GUARD})
    return {
        "steps": rows,
        "all_command_columns_identical_across_conditions": all(
            r["commands_identical"] for r in rows),
        "first_contradiction_step": next(
            (r["step"] for r in rows if not r["compatible"]), None)}


def run(trajectories, paper_curves, output, tol=TOL):
    stored = mt.load_npz(trajectories)
    if "traces" not in stored:
        raise ValueError("trajectories.npz is missing traces")
    pairing = mt.verify_pairing(stored["traces"], stored.get("seeds", []),
                                stored.get("conditions", []),
                                stored.get("columns", []))
    paper = mt.load_paper_curves(paper_curves)
    red = mt.commanded_red_detuning(stored["traces"])
    n = pairing["episodes_per_condition"]
    pcurves = {name: paper[name] for name in CONDS}
    labels, coords, targets, rows = [], [], [], []
    for ci, name in enumerate(CONDS):
        for k in range(25):
            vals = [red[ci][s][k] for s in range(n)]
            p, mu = pcurves[name][k], statistics.fmean(vals)
            bnd, lo, hi = range_bound(vals, p)
            rows.append({
                "cond": name, "step": k+1, "paper": p,
                "seed_min": lo, "seed_max": hi, "mean": mu, "diff": mu-p,
                "sd": mt.sample_sd(vals), "range_lb": bnd,
                "range_excess": max(0.0, bnd-TOL),
                "within": abs(mu-p) <= tol + GUARD})
            labels.append(f"{name}:{k+1}")
            coords.append(vals)
            targets.append(p)

    def scope(name, keep):
        idx = [i for i, lab in enumerate(labels)
               if keep(int(lab.rsplit(":", 1)[1]))]
        res = analyze_constraints([labels[i] for i in idx],
                                  [coords[i] for i in idx],
                                  [targets[i] for i in idx], tol)
        res["scope"] = name
        return res

    feasibility = {
        "full_1_to_25": scope("all 50 points", lambda s: True),
        "early_1_to_15": scope("steps 1..15, both conditions", lambda s: s <= 15),
        "late_16_to_25": scope("steps 16..25, both conditions", lambda s: s >= 16)}
    pre = pre_jump_check(red, pcurves, n)
    within = sum(r["within"] for r in rows)
    metrics = {
        "scope": "Fig. 4b left simulation, fixed local policy, 200 paired seeds, common weights",
        "paper": {"doi": "10.1038/s41467-024-52775-8",
                  "figure": "https://www.nature.com/articles/s41467-024-52775-8/figures/4"},
        "inputs": {"trajectories": Path(trajectories).name,
                   "trajectories_sha256": sha256(trajectories),
                   "paper_curves": Path(paper_curves).name,
                   "paper_curves_sha256": sha256(paper_curves)},
        "gamma_mhz": GAMMA, "tolerance_Gamma": tol,
        "weight_model": {
            "weights": "w_s>=0, sum_s w_s=1, common to both conditions and all steps",
            "weighted_mean": "sum_s w_s * (-set_MHz/6.063)",
            "constraint": "|weighted_mean-paper|<=0.01 Gamma at all 50 points"},
        "pairing_checks": pairing, "pre_jump_steps_1_to_15": pre,
        "equal_weight": {
            "baseline": "uniform 1/200 on the same 200 paired seeds",
            "count_within_0p01_of_50": within,
            "max_abs_equal_weight_minus_paper_Gamma": max(abs(r["diff"]) for r in rows),
            "all_50_within_0p01": within == 50},
        "feasibility": feasibility, "per_step": rows,
        "limitations": [
            "Only this fixed local policy and archived 200 paired seeds (0..199); "
            "not an inference about all possible seeds, author sampling, training "
            "seeds, or unpublished author raw data.",
            "Paper targets are 3-decimal digitized readings (~0.01 Gamma), not "
            "per-episode records; lower bounds certify infeasibility in this batch, "
            "not exact minima. No new training, sampling, or protocol changes."],
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    fields = ["condition", "step", "paper_Gamma", "seed_min_Gamma",
              "seed_max_Gamma", "equal_weight_mean_Gamma",
              "equal_weight_minus_paper_Gamma", "sample_sd_Gamma",
              "range_required_tolerance_lower_bound_Gamma",
              "range_excess_over_0p01_Gamma", "equal_weight_within_0p01"]
    with output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(fields)
        for r in rows:
            w.writerow([r["cond"], r["step"], f"{r['paper']:.3f}",
                f"{r['seed_min']:.6f}", f"{r['seed_max']:.6f}",
                f"{r['mean']:.6f}", f"{r['diff']:.6f}", f"{r['sd']:.6f}",
                f"{r['range_lb']:.6f}", f"{r['range_excess']:.6f}",
                "true" if r["within"] else "false"])
    return metrics


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--trajectories", type=Path, default=BASE/"trajectories.npz")
    ap.add_argument("--paper-curves", type=Path, default=BASE/"paper-curves.csv")
    a = ap.parse_args(argv)
    run(a.trajectories, a.paper_curves, a.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
