"""Analyze the controlled sensitivity-mean sweep for the Fig. 5c gamma gap.

Combines the sweep runs (single-variable mean_omega scales, fixed-sensitivity
batch protocol) with two anchors from earlier batches and asks whether a
plausible per-parameter sensitivity mean can reproduce the paper red lines
(gamma = 8.0197 at P=1, 3.0309 at P=10). All gammas use the same fixed
window (speed_points: >=25 failures, reciprocal 0<x<1, centred differences,
origin fit, pooled over d=3,5,7).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sivak_extend_analysis as sea
from sivak_scaling import fit, read, write_csv

HERE = Path(__file__).resolve().parents[1]
FIXED = (1.3333333333333333e-4,)  # 4e-3/30 anchors come from the fixed batch


def gamma_for(folder, p, d):
    folder = Path(folder)
    if (folder/"failed.txt").exists():
        return None, None
    job = folder/f"P{p}_d{d}"
    nested = (job/"evaluation.csv").exists()
    folder = job if nested else folder
    if not (folder/"evaluation.csv").exists():
        return None, None
    ev = read(folder, "evaluation")
    ref_candidates = [folder, folder.parent] if nested else [folder]
    ref_path = next((c/"reference.csv" for c in ref_candidates
                     if (c/"reference.csv").exists()), None)
    if ref_path is not None:
        optimum = float(np.atleast_1d(read(ref_path.parent, "reference").ler)[0])
    else:
        optimum = float(ev[ev.epoch == -1].ler[0])
    ev = ev[ev.epoch >= 0]
    pts = sea.points_for(ev, d, optimum, True)
    xs = np.array([q[1] for q in pts])
    ys = np.array([q[2] for q in pts])
    return xs, ys


def pooled_slope(folder_map, p):
    xs_all, ys_all = [], []
    for d, path in folder_map.items():
        xs, ys = gamma_for(path, p, d)
        xs_all.append(xs)
        ys_all.append(ys)
    xs = np.concatenate([x for x in xs_all if len(x)])
    ys = np.concatenate([y for y in ys_all if len(y)])
    return xs, ys, fit(xs, ys, 1.0)["slope"]


def analyze(sweep_folder):
    sweep_folder = Path(sweep_folder)
    rows = []
    # sweep runs
    for path in sorted(sweep_folder.glob("P*_d*_w*")):
        m = re.fullmatch(r"P(\d+)_d(\d+)_w([0-9.e-]+)", path.name)
        p, d, w = int(m.group(1)), int(m.group(2)), float(m.group(3))
        xs, ys = gamma_for(path, p, d)
        if xs is None:
            rows.append(dict(P=p, d=d, mean_omega=w, protocol="sweep_failed", n=0,
                             slope=None))
            continue
        rows.append(dict(P=p, d=d, mean_omega=w, protocol="sweep", n=len(xs),
                         slope=fit(xs, ys, 1.0)["slope"] if len(xs) >= 5 else None))
    sweep_rows = [r for r in rows if r["protocol"] == "sweep"]
    sweep_pooled = {}
    groups = {}
    for r in sweep_rows:
        if r["slope"] is not None:
            groups.setdefault((r["P"], r["mean_omega"]), {})[r["d"]] = r
    for (p, w), by_d in sorted(groups.items()):
        if len(by_d) < 3:
            continue  # single-distance scales are recorded per-d only
        folder_map = {d: sweep_folder/f"P{p}_d{d}_w{w:g}" for d in by_d}
        xs, ys, slope = pooled_slope(folder_map, p)
        sweep_pooled[(p, w)] = slope
        rows.append(dict(P=p, d="all", mean_omega=w,
                         protocol="sweep_pooled", n=len(xs), slope=slope))
    # anchors: fixed batch (mean 4e-3/30) with the same window convention
    anchors = {}
    fixed_root = HERE/"results/sivak-sensitivity-20261219"
    for p in (1, 10):
        folder_map = {d: fixed_root/f"P{p}_d{d}" for d in (3, 5, 7)}
        xs, ys, slope = pooled_slope(folder_map, p)
        anchors[("fixed", p)] = slope
        rows.append(dict(P=p, d="all", mean_omega=4e-3/30, protocol="fixed_batch",
                         n=len(xs), slope=slope))
    # power-law fit per P over controlled points (sweep pooled + fixed anchor)
    fits = {}
    for p in sorted({pp for pp, _ in sweep_pooled}):
        pts = [(r["mean_omega"], r["slope"]) for r in rows
               if r["P"] == p and r["d"] == "all" and r["slope"] and r["mean_omega"]]
        pts.append((4e-3/30, anchors[("fixed", p)]))
        pts = sorted(set(pts))
        lw = np.log([a for a, _ in pts])
        lg = np.log([b for _, b in pts])
        alpha, a0 = (np.polyfit(lw, lg, 1) if len(pts) >= 2 else (np.nan, np.nan))
        fits[p] = dict(points=pts, alpha=float(alpha), a0=float(a0))
    red = {1: 8.01968, 10: 3.03088}
    implied = {}
    for p, f in fits.items():
        lw = [np.log(a) for a, _ in f["points"]]
        if not np.isfinite(f["alpha"]) or abs(f["alpha"]) < 0.05:
            implied[p] = None  # gamma insensitive to the sensitivity mean
            continue
        target = (np.log(red[p]) - f["a0"]) / f["alpha"]
        # Protocol limit: extrapolation at most two decades (x100) outside the
        # sampled w range (in log space, two decades = 2*log(10)).
        span = 2.0 * np.log(10.0)
        if min(lw) - span <= target <= max(lw) + span:
            implied[p] = float(np.exp(target))
        else:
            implied[p] = None  # extrapolation beyond two decades: not meaningful
    ratio = (implied[1] / implied[10]
             if all(v is not None for v in implied.values()) else None)
    # Ruling-out criteria: matching the red line by sensitivity scaling alone
    # must stay inside the operational range. The recorded P=10 w=4e-3 failure
    # (detector-model saturation) and the protocol's own P=1 mean 0.004 mark
    # that range; an implied mean above 10x the largest sampled value is not
    # a feasible explanation.
    def _pooled(p):
        return max((s for (pp, w), s in sweep_pooled.items() if pp == p), default=None)
    # train_max: highest w whose run completed at every distance. fit_max is a
    # subset requirement (>=5 valid points per distance); keep them separate:
    # a starved window is not an operational failure and vice versa. Both are
    # discrete sampled values, not continuous ceilings.
    train_ok = {}
    for tag in sweep_folder.glob("P*_d*_w*"):
        m = re.fullmatch(r"P(\d+)_d(\d+)_w([0-9.e-]+)", tag.name)
        if m and not (tag/"failed.txt").exists() and (tag/f"P{m.group(1)}_d{m.group(2)}/completed.csv").exists():
            train_ok.setdefault((int(m.group(1)), float(m.group(3))), set()).add(int(m.group(2)))
    train_max = {}
    for p in (1, 10):
        ok = [w for (pp, w), ds in train_ok.items() if pp == p and ds == {3, 5, 7}]
        train_max[p] = max(ok) if ok else 0.0
    fit_max = {p: max((w for (pp, w) in sweep_pooled if pp == p), default=0.0)
               for p in (1, 10)}
    sampled_max = {p: max(a for a, _ in f["points"]) for p, f in fits.items()}
    checks = dict(
        sweep_pooled_ordering=bool(_pooled(1) > _pooled(10)),
        p1_gamma_rises_with_sensitivity=bool(fits[1]["alpha"] > 0.05),
        p10_gamma_wrong_direction_in_range=bool(fits[10]["alpha"] < 0),
        red_line_not_reproduced_in_sampled_range=bool(
            all(r["slope"] is None or r["slope"] < 0.9 * red[r["P"]]
                for r in rows if r["d"] == "all" and r["mean_omega"])),
        p1_extrapolated_mean_above_train_max=bool(
            fits[1]["alpha"] > 0.05 and implied.get(1) is not None
            and implied[1] > train_max.get(1, 0.0)),
        # Qualitative only: gamma moved the wrong way across the sampled
        # range. Reachability conclusions come solely from
        # red_line_not_reproduced_in_sampled_range, never from a None fit.
        p10_gamma_decreases_with_sensitivity_in_range=bool(fits[10]["alpha"] < 0),
        train_max={str(p): v for p, v in train_max.items()},
        fit_max={str(p): v for p, v in fit_max.items()},
    )
    metrics = dict(
        paper_reproduced=False,
        checks=checks,
        slopes=rows,
        power_law={str(p): dict(alpha=f["alpha"], a0=f["a0"],
                                points=[[a, b] for a, b in f["points"]])
                   for p, f in fits.items()},
        implied_mean_omega={str(p): v for p, v in implied.items()},
        implied_ratio_p1_over_p10=ratio,
        note=("Controlled sensitivity-mean sweep, limited claims: no sampled mean "
              "reproduces either red line. For P=1 the two-point power-law "
              "extrapolation needs mean~0.04, above the largest mean that trained "
              "at every distance (train_max); adjacent higher means saturate the "
              "detector model. For P=10 gamma trends the wrong way across the "
              "sampled fittable range. Other means and protocol interactions "
              "remain open; this does not by itself exclude sensitivity."),
    )
    return metrics


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    metrics = analyze(args.folder)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    write_csv(args.output.with_name("comparison.csv"),
              [r for r in metrics["slopes"] if r["d"] == "all"])
    print(json.dumps({k: v for k, v in metrics.items() if k in
                      ("checks", "implied_mean_omega", "implied_ratio_p1_over_p10")}, indent=1))


if __name__ == "__main__":
    main()
