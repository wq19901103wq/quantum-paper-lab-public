"""Analyze the controlled floor-noise scan for the Fig. 5c gamma gap.

Fixed-sensitivity protocol (exact mean_omega = 4e-3/30) with floor level
scaled by c in {0.5, 1, 2, 4} and a mean-preserving gate-class pattern arm.
All gammas use the same fixed window as the earlier sweeps (speed_points:
>=25 failures, reciprocal 0<x<1, centred differences, origin fit, pooled
over d=3,5,7). Limited-claims style: report trends and bounded comparisons,
no extrapolation verdicts beyond the sampled range.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sivak_sensitivity_sweep_analysis as sens
from sivak_scaling import fit, read, write_csv

HERE = Path(__file__).resolve().parents[1]
LEVELS = (0.5, 1.0, 2.0, 4.0)
PATTERN_TAG = "gatepattern"
red = {1: 8.01968, 10: 3.03088}


def arm_gamma(root, p, d):
    return sens.gamma_for(root, p, d)


def analyze(folder):
    folder = Path(folder)
    rows = []
    pooled = {}
    def pool_arm(p, arm_name, root_for):
        """Per-d rows plus a merge over eligible distances (>=5 valid points
        AND a floor reference with >=25 failures), the learning_speed /
        velocities convention; starved distances stay in the per-d record."""
        xs_all, ys_all = [], []
        for d in (3, 5, 7):
            root = root_for(d)
            xs, ys = arm_gamma(root, p, d)
            ref_ok = True
            ref = root/"reference.csv"
            if (root/f"P{p}_d{d}/reference.csv").exists():
                ref = root/f"P{p}_d{d}/reference.csv"
            if ref.exists():
                import numpy as _np
                ref_rows = read(ref.parent, "reference")
                ref_ok = int(_np.atleast_1d(ref_rows.failures)[0]) >= 25
            if xs is None or len(xs) < 5 or not ref_ok:
                rows.append(dict(P=p, arm=arm_name, d=d,
                                 n=0 if xs is None else len(xs), slope=None,
                                 n_distances=None, ref_failures_ok=ref_ok))
                continue
            rows.append(dict(P=p, arm=arm_name, d=d, n=len(xs),
                             slope=fit(xs, ys, 1.0)["slope"], n_distances=None,
                             ref_failures_ok=ref_ok))
            xs_all.append(xs)
            ys_all.append(ys)
        if xs_all:
            xs = np.concatenate(xs_all)
            ys = np.concatenate(ys_all)
            slope = fit(xs, ys, 1.0)["slope"]
            pooled[(p, arm_name)] = slope
            rows.append(dict(P=p, arm=arm_name, d="all", n=len(xs), slope=slope,
                             n_distances=len(xs_all)))
        else:
            rows.append(dict(P=p, arm=arm_name, d="all", n=0, slope=None,
                             n_distances=0))

    for p in (1, 10):
        for c in LEVELS:
            pool_arm(p, f"f{c:g}", lambda d, c=c: folder/f"P{p}_d{d}_f{c:g}")
        pool_arm(p, PATTERN_TAG, lambda d: folder/f"P{p}_d{d}_{PATTERN_TAG}")

    checks = {}
    for p in (1, 10):
        base = pooled.get((p, "f1"))
        checks[f"p{p}_reference_arm_present"] = base is not None
        if base is None:
            continue
        levels = [pooled.get((p, f"f{c:g}")) for c in LEVELS]
        checks[f"p{p}_gamma_spread_over_levels"] = bool(
            all(v is not None for v in levels) and max(levels) > min(levels))
        checks[f"p{p}_level_ratio_max_over_base"] = float(
            max(v for v in levels if v is not None) / base)
        pat = pooled.get((p, PATTERN_TAG))
        checks[f"p{p}_pattern_over_base"] = float(pat / base) if pat else None
        # Pattern effect on a common distance set (merge each arm over the
        # distances where BOTH arms are eligible).
        def eligible_ds(arm_name):
            return {r["d"] for r in rows
                    if r["P"] == p and r["arm"] == arm_name
                    and r["d"] != "all" and r["slope"] is not None}
        common = sorted(eligible_ds("f1") & eligible_ds(PATTERN_TAG))
        if common:
            def slope_over(arm_name):
                xs_all, ys_all = [], []
                for d in common:
                    x, y = arm_gamma(folder/f"P{p}_d{d}_{arm_name}", p, d)
                    xs_all.append(x)
                    ys_all.append(y)
                return fit(np.concatenate(xs_all), np.concatenate(ys_all), 1.0)["slope"]
            checks[f"p{p}_pattern_over_base_common_d"] = float(
                slope_over(PATTERN_TAG) / slope_over("f1"))
        checks[f"p{p}_red_line_not_reproduced"] = bool(
            all(v is None or v < 0.9 * red[p]
                for v in levels + [pat]))
    metrics = dict(
        paper_reproduced=False,
        checks=checks,
        slopes=rows,
        note=("Controlled floor-noise scan at exact mean_omega=4e-3/30. "
              "f1 is the reference arm (same configuration as the sensitivity "
              "sweep's fixed-batch anchor modulo exact-mean omega "
              "normalisation); gatepattern is the mean-preserving two-level "
              "gate-class pattern. Limited claims: trends within the sampled "
              "range only."),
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
    write_csv(args.output.with_name("comparison.csv"), metrics["slopes"])
    print(json.dumps(metrics["checks"], indent=1))


if __name__ == "__main__":
    main()
