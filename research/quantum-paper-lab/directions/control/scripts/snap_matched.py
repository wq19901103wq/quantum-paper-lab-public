"""Pair archived KD predictions with a matched physically fine-tuned SNAP MLP."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

RESULTS = Path(__file__).resolve().parents[1] / "results"
DATA = RESULTS / "qudit-snap-learning-10000-20261102"
OLD = RESULTS / "qudit-snap-distill-20261102"
FIXED = RESULTS / "snap-matched-20261215"
LOSS = "squared_trace_infidelity"
SEED = 20261102


def check_angles(x, y):
    if not np.array_equal(x, y) or x.shape != (1000,) or not np.isfinite(x).all():
        raise ValueError("Test angle mismatch")


def refit(dest):
    import jax.numpy as jnp
    from qudit_snap import Config
    from qudit_snap_distill import train, evaluation
    from qudit_snap_learning import atomic_npz
    from qudit_snap_search_finetune import fine_tune

    config = Config(**json.loads((DATA / "run.json").read_text())["physical_config"])
    with np.load(DATA / "dataset.npz") as a:
        angles, smoothed = a["angles"], a["smoothed"]
        tr, dev, test = a["train"], a["dev"], a["test"]
    if (len(tr), len(dev), len(test)) != (8000, 1000, 1000) or not np.array_equal(
        np.sort(np.concatenate([tr, dev, test])), np.arange(10000)
    ):
        raise ValueError("Invalid split")

    def split(i):
        return jnp.asarray(angles[i] / np.pi)[:, None], jnp.asarray(smoothed[i])

    model, params, center, scale, dev_mse = train(
        (64, 64), *split(tr), *split(dev), SEED, 50, 32
    )
    theta, _, before = evaluation(model, params, center, scale, angles[test], config)
    with np.load(OLD / "baseline-64x64.npz") as base:
        check_angles(angles[test], base["angles"])
        errors = {}
        for k, x in [("coefficients", theta), (LOSS, before[LOSS])]:
            np.testing.assert_allclose(x, base[k], rtol=0, atol=1e-9, equal_nan=False)
            errors[k] = float(np.max(np.abs(x - base[k])))
    print("Baseline matched", dev_mse, errors, flush=True)
    params, history = fine_tune(model, params, center, scale, config, SEED, 10, 25, 512)
    theta, _, after = evaluation(model, params, center, scale, angles[test], config)
    atomic_npz(dest / "finetuned.npz", angles=angles[test], coefficients=theta, **after)
    log = dict(seed=SEED, dev_mse=dev_mse, max_abs_drift=errors, history=history)
    (dest / "training.json").write_text(json.dumps(log, indent=2) + "\n")


def compare(data, output):
    columns = {}
    with np.load(DATA / "dataset.npz") as a:
        angles = a["angles"][a["test"]]
    for name, file in [
        ("baseline", OLD / "baseline-64x64.npz"),
        ("kd", OLD / "kd-64x64.npz"),
        ("finetuned", data / "finetuned.npz"),
    ]:
        with np.load(file) as a:
            check_angles(angles, a["angles"])
            v = a[LOSS]
            if v.shape != angles.shape or not ((v >= 0) & (v <= 1)).all():
                raise ValueError("Invalid infidelity")
            columns[name] = v
    delta = columns["kd"] - columns["finetuned"]
    result = {
        k: dict(mean=float(v.mean()), maximum=float(v.max()))
        for k, v in columns.items()
    }
    result.update(
        n=len(delta),
        kd_minus_finetuned=float(delta.mean()),
        kd_lower=int((delta < 0).sum()),
        tied=int((delta == 0).sum()),
        same_direction=bool(delta.mean() < 0),
    )
    with output.with_name("comparison.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["angle_rad", *columns.keys(), "kd_minus_finetuned"])
        writer.writerows(zip(angles, *columns.values(), delta, strict=True))
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    dest = args.output.parent
    dest.mkdir(parents=True, exist_ok=True)
    if args.train:
        if (dest / "finetuned.npz").exists():
            parser.error("choose a fresh training directory")
        refit(dest)
    compare(dest if args.train else FIXED, args.output)
