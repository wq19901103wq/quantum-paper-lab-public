"""Recount Anteneh Fig. 5a wins and bound fixed-model wins jointly."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from ensemble_holdout import ARCHIVE, DELTA, NAMES, PLAN, PREVIOUS, old_metrics, scores, summarize

SEED = 20261228
REPEATS = 20_000
EPS = 1e-8


def win_bounds(lower, upper):
    """A strict win requires a negative ensemble-minus-single gap."""
    return np.stack([(upper < 0).sum(axis=-1), (lower < 0).sum(axis=-1)], axis=-1)


def simultaneous(mse, repeats=REPEATS, seed=SEED):
    """Paired block bootstrap for RMSE gaps, with a fixed delta-method scale.

    mse axes are group, detuning, single/ensemble, and aligned block.
    """
    blocks = mse.shape[-1]
    rmse = np.sqrt(mse.mean(axis=-1) + EPS)
    gap = rmse[:, :, 1] - rmse[:, :, 0]
    influence = mse / (2 * rmse[..., None])
    se = (influence[:, :, 1] - influence[:, :, 0]).std(axis=-1, ddof=1) / np.sqrt(blocks)
    if not np.isfinite(se).all() or np.any(se <= 0):
        raise ValueError("Each paired gap needs a positive finite standard error")

    rng = np.random.default_rng(seed)
    maxima = np.zeros(repeats)
    probabilities = np.full(blocks, 1 / blocks)
    for k in range(mse.shape[1]):
        weights = rng.multinomial(blocks, probabilities, size=repeats) / blocks
        # One row of weights represents the same test trajectories for all predictors.
        means = weights @ mse[:, k].reshape(-1, blocks).T
        draws = np.sqrt(means.reshape(repeats, mse.shape[0], 2) + EPS)
        deviations = (draws[:, :, 1] - draws[:, :, 0] - gap[:, k]) / se[:, k]
        maxima = np.maximum(maxima, np.abs(deviations).max(axis=1))
    rank = int(np.ceil(.95 * (repeats - 1)))
    critical = float(np.partition(maxima, rank)[rank])
    return gap - critical * se, gap + critical * se, se, critical


def verify_points(old, fresh):
    """Compare all published rows, including order, model identity and differences."""
    with (ARCHIVE / "comparison.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != len(NAMES) * 2 * len(DELTA):
        raise ValueError("Unexpected comparison row count")
    fields = ("original_single", "original_ensemble", "new_single", "new_ensemble",
              "change_single", "change_ensemble", "new_gap")
    index = 0
    for name, current in zip(NAMES, fresh):
        for metric, previous, now in zip(("rmse", "variance"), old[name], current):
            for delta, a, b in zip(DELTA, previous, now):
                row = rows[index]
                if (row["model"], row["metric"], float(row["detuning"])) != (name, metric, delta):
                    raise ValueError(f"Mismatched comparison row {index}")
                np.testing.assert_allclose([float(row[field]) for field in fields],
                                           [*a, *b, *(b - a), b[1] - b[0]], rtol=0, atol=2e-14)
                index += 1
    return index


def run(output):
    archive_record = json.loads((ARCHIVE / "run.json").read_text())
    inputs = {}
    for path in (ARCHIVE / "blocks.npz", PREVIOUS, PLAN, ARCHIVE / "comparison.csv"):
        relative = str(path.relative_to(ARCHIVE.parents[1]))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        expected = archive_record["input_sha256"].get(relative)
        if expected is None:
            expected = archive_record["output_sha256"][path.name]
        if digest != expected:
            raise ValueError(f"Archive digest mismatch: {relative}")
        inputs[relative] = digest

    with np.load(ARCHIVE / "blocks.npz", allow_pickle=False) as data:
        if set(data.files) != set(NAMES):
            raise ValueError("Expected the author pair and all three retrained pairs")
        arrays = np.stack([data[name] for name in NAMES])
    old = old_metrics()
    fresh = np.stack([scores(blocks) for blocks in arrays])
    row_count = verify_points(old, fresh)
    lower, upper, se, critical = simultaneous(arrays[:, :, 1])
    bounds = win_bounds(lower, upper)
    refs = json.loads(PLAN.read_text())["author_test_rmse"]
    logged = np.array([refs["single"], refs["ensemble"]])
    groups = {}
    for index, name in enumerate(NAMES):
        original = old[name]
        holdout = fresh[index]
        prior_gap = original[0, :, 1] - original[0, :, 0]
        gap = holdout[0, :, 1] - holdout[0, :, 0]
        points = [
            dict(delta=float(delta), original_rmse=original[0, k].tolist(),
                 holdout_rmse=holdout[0, k].tolist(),
                 holdout_minus_original_rmse=(holdout[0, k] - original[0, k]).tolist(),
                 original_minus_author_rmse=(original[0, k] - old["author"][0, k]).tolist(),
                 holdout_minus_author_rmse=(holdout[0, k] - fresh[0, 0, k]).tolist(),
                 original_gap=float(prior_gap[k]), holdout_gap=float(gap[k]),
                 gap_change=float(gap[k] - prior_gap[k]), se=float(se[index, k]),
                 simultaneous_ci95=[float(lower[index, k]), float(upper[index, k])])
            for k, delta in enumerate(DELTA)
        ]
        groups[name] = dict(
            original=summarize(original), holdout=summarize(holdout),
            original_mean_minus_logged=(original[0].mean(axis=0) - logged).tolist(),
            holdout_mean_minus_logged=(holdout[0].mean(axis=0) - logged).tolist(),
            wins_ci95=bounds[index].tolist(),
            lost_sample_wins=np.flatnonzero((prior_gap < 0) & (gap >= 0)).tolist(),
            gained_sample_wins=np.flatnonzero((prior_gap >= 0) & (gap < 0)).tolist(),
            points=points,
        )
    record = dict(paper_id="doi:10.1088/1361-6455/aeb055", arxiv="2509.10756v4",
                  inputs_sha256=inputs, verified_comparison_rows=row_count,
                  bootstrap_seed=SEED, repeats=REPEATS, family_size=lower.size,
                  critical_value=critical, logged_rmse=logged.tolist(), groups=groups)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
