"""Predict Winklmann Figs. 4 and 5 from a PSF and two background conventions."""

import argparse
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from threadpoolctl import threadpool_limits
from atom_fisher import SN_OCCUPIED, psf_design, scalar_information, fisher_matrix
from fisher_joint import optimal_single_threshold, DECADE_PT, HALF_WIDTH_PT

BASE = Path(__file__).resolve().parents[1] / "results"
TABLE = BASE / "detection-half-20261216/bounds.csv"
PSF = BASE / "detection-threshold-20261215/frames.npz"
TRACES = {"NN": np.zeros((5, 5)), "SN": SN_OCCUPIED, "AN": np.ones((5, 5))}
MODES = ("rate", "fixed", "rate_dose", "fixed_dose")
OPTICAL_RATE = 28000 * 0.86 * (1 - math.sqrt(1 - 0.65**2)) / 2


def background(ms, mode, k):
    if mode not in MODES:
        raise ValueError(mode)
    t = k / OPTICAL_RATE if mode.endswith("_dose") else ms * 0.001
    return 0.2 * t + 0.016 * (t if mode.startswith("rate") else 1.0)


def estimate(design, spatial, info, b, k):
    variances = []
    for occupied in (0, 1):
        lam = b + k * (spatial + occupied * design[:, 12])
        f = fisher_matrix(design, np.exp(info(np.log(lam))))
        np.linalg.cholesky(f)
        variances.append(float(np.linalg.solve(f, np.eye(25)[:, 12])[12]))
    t = optimal_single_threshold(k, *variances)
    return dict(
        empty_var=variances[0],
        occupied_var=variances[1],
        threshold=t["threshold"],
        fp=t["fp"],
        fn=t["fn"],
    )


def predict(settings, epsilon):
    with np.load(PSF, allow_pickle=False) as z:
        design = psf_design(z["psf81"])
    high = 0.04 + max(k for ms, g, k in settings) * design.sum(axis=1).max()
    knots = np.geomspace(0.001, high, 1536)

    def integrate(xs):
        return np.array([scalar_information(x, epsilon=epsilon, dq=0.1)[0] for x in xs])

    info = PchipInterpolator(np.log(knots), np.log(integrate(knots)), extrapolate=False)
    probe = np.sqrt(knots[:-1:4] * knots[1::4])
    err = float(np.max(np.abs(np.exp(info(np.log(probe))) / integrate(probe) - 1)))
    predictions = {}
    for g, mask in TRACES.items():
        neighbours = mask.copy()
        neighbours[2, 2] = 0
        spatial = design @ neighbours.ravel()
        for ms, name, k in settings:
            if g != name:
                continue
            for mode in MODES:
                b = background(ms, mode, k)
                predictions[mode, ms, g] = dict(
                    ms=ms,
                    group=g,
                    photons=k,
                    mode=mode,
                    background=b,
                    **estimate(design, spatial, info, b, k),
                )
    return predictions, err


def compare(predictions, targets):
    rows = []
    for (mode, ms, g), data in predictions.items():
        row = data.copy()
        for field in ("empty_var", "occupied_var", "fp", "fn"):
            text = targets[ms, g][field]
            ref = float(text) if text else None
            row[field + "_paper"] = ref
            row[field + "_delta"] = data[field] - ref if text else None
            if field.endswith("var"):
                row[field + "_relative"] = data[field] / ref - 1
            else:
                row[field + "_pt"] = (
                    DECADE_PT * math.log10(data[field] / ref) if text else None
                )
        rows.append(row)
    return rows


def summarize(rows):
    rel = [abs(r[f + "_relative"]) for r in rows for f in ("empty_var", "occupied_var")]
    diff = [abs(r[f + "_delta"]) for r in rows for f in ("empty_var", "occupied_var")]
    inside = [abs(r[f + "_pt"]) for r in rows if r["ms"] <= 40 for f in ("fp", "fn")]
    return dict(
        variances=len(rel),
        within_one_percent=sum(v <= 0.01 for v in rel),
        within_half_last_place=sum(v <= 0.005 for v in diff),
        max_relative=max(rel),
        max_abs_variance=max(diff),
        points=len(inside),
        hits=sum(d <= HALF_WIDTH_PT for d in inside),
        max_pt=max(inside),
        outside_hits=sum(
            abs(r[f + "_pt"]) <= HALF_WIDTH_PT
            for r in rows
            if r["ms"] == 50
            for f in ("fp", "fn")
        ),
    )


def run(path):
    with TABLE.open() as f:
        targets = {(int(r["ms"]), r["group"]): r for r in csv.DictReader(f)}
    inputs = [(ms, g, float(r["photons"])) for (ms, g), r in targets.items()]
    if len(inputs) != 36:
        raise ValueError("source table")
    metrics = dict(
        paper_reproduced=False,
        scope="Fisher diagnostic only",
        optical_rate=OPTICAL_RATE,
        half_width_pt=HALF_WIDTH_PT,
    )
    combined = []
    with threadpool_limits(limits=1):
        for name, eps in (("paper", 1e-8), ("refined", 1e-12)):
            pred, err = predict(inputs, eps)
            rows = compare(pred, targets)
            combined.extend(dict(epsilon=eps, **r) for r in rows)
            metrics[name] = dict(
                epsilon=eps,
                interpolation_max_rel=err,
                **{m: summarize([r for r in rows if r["mode"] == m]) for m in MODES},
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, allow_nan=False, indent=2) + "\n")
    with path.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=combined[0], lineterminator="\n")
        w.writeheader()
        w.writerows(combined)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    run(p.parse_args().output)
