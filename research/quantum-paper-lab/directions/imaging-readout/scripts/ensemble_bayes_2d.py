"""Recompute the archived two-parameter Bayes predictions in both RMSE units.

The fixed author notebook averages NN squared errors over samples AND outputs,
but sums the two parameter MSEs for Bayes. Keep both; do not rank methods on
incompatible scales. This script reads predictions, not trajectories, and does
not rerun UltraNest or train a network.
"""
import argparse
import hashlib
import io
import json
import platform
import resource
import sys
import time
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cache", "labels", "source", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    labels = np.load(args.labels, allow_pickle=False)
    if labels.shape != (1600, 2) or not np.isfinite(labels).all():
        raise ValueError("Expected the original 1,600 (delta, omega) pairs")
    squared_error = np.zeros_like(labels, dtype=np.float64)
    error_sum = np.zeros_like(squared_error)
    # Each file holds 1,000 samples per pair, in (omega, delta) order.
    members = []
    with zipfile.ZipFile(args.cache) as archive:
        for batch in range(10):
            name = ("results_cache/bayesian_estimation/2D/estimationBayes2DUltranest/"
                    f"uniform_2d_predictions_{batch}.npy")
            raw = archive.read(name)
            values = np.load(io.BytesIO(raw), allow_pickle=False)
            if values.shape != (2, 1600000) or not np.isfinite(values).all():
                raise ValueError(f"Unexpected predictions in {name}: {values.shape}")
            predictions = values[::-1].reshape(2, 1600, 1000).transpose(1, 2, 0)
            errors = predictions - labels[:, None, :]
            squared_error += (errors ** 2).sum(axis=1)
            error_sum += errors.sum(axis=1)
            members.append(dict(name=name, samples=1600000,
                                sha256=hashlib.sha256(raw).hexdigest()))
    samples = 10000
    mse = squared_error / samples
    bias = error_sum / samples
    vector_rmse = np.sqrt(mse.sum(axis=1))
    component_rmse = np.sqrt(mse.mean(axis=1))
    notebook_nn_rmse = np.sqrt(mse.mean(axis=1) + 1e-8)
    np.testing.assert_allclose(vector_rmse, np.sqrt(2) * component_rmse,
                               rtol=1e-14, atol=1e-14)
    np.savez_compressed(args.output / "curves.npz", labels=labels,
                        mse_delta=mse[:, 0], mse_omega=mse[:, 1], bias=bias,
                        vector_rmse=vector_rmse, component_rmse=component_rmse,
                        notebook_nn_rmse=notebook_nn_rmse)
    records = [dict(delta=float(label[0]), omega=float(label[1]), samples=samples,
                    mse_delta=float(mse[i, 0]), mse_omega=float(mse[i, 1]),
                    bias_delta=float(bias[i, 0]), bias_omega=float(bias[i, 1]),
                    original_bayes_vector_rmse=float(vector_rmse[i]),
                    component_rmse=float(component_rmse[i]),
                    nn_notebook_convention_rmse=float(notebook_nn_rmse[i]))
               for i, label in enumerate(labels)]
    # Build coordinates by values instead of assuming the notebook reshape order.
    deltas, omegas = (np.unique(labels[:, j]) for j in range(2))
    ix, iy = np.searchsorted(deltas, labels[:, 0]), np.searchsorted(omegas, labels[:, 1])
    if len(deltas) != 40 or len(omegas) != 40 or len(set(zip(ix, iy))) != 1600:
        raise ValueError("Labels are not a complete 40 x 40 grid")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, values, title in zip(axes, (vector_rmse, component_rmse),
        ("Bayes cache: vector RMSE", "Same predictions: per-component RMSE")):
        grid = np.empty((40, 40))
        grid[iy, ix] = values
        plot = ax.pcolormesh(deltas, omegas, grid, shading="nearest", cmap="viridis")
        fig.colorbar(plot, ax=ax, label="Error / gamma")
        ax.set(title=title, xlabel="Delta / gamma", ylabel="Omega / gamma")
    fig.savefig(args.output / "comparison.png", dpi=160)
    fig.savefig(args.output / "comparison.pdf")
    plt.close(fig)
    metrics = dict(records=records, parameter_pairs=1600, samples_per_pair=samples,
        total_cached_predictions=16000000,
        mean_point_vector_rmse=float(vector_rmse.mean()),
        mean_point_component_rmse=float(component_rmse.mean()),
        mean_point_nn_notebook_convention_rmse=float(notebook_nn_rmse.mean()),
        global_vector_rmse=float(np.sqrt(mse.sum(axis=1).mean())),
        global_component_rmse=float(np.sqrt(mse.mean())),
        dimension_scale_factor=float(np.sqrt(2)),
        formulas=dict(author_bayes="sqrt(MSE_delta + MSE_omega)",
                      author_neural="sqrt((MSE_delta + MSE_omega)/2 + 1e-8)",
                      matched_component="sqrt((MSE_delta + MSE_omega)/2)"),
        caveats=["Cached author predictions; no new UltraNest inference or training.",
                 "No 2D ensemble weights/predictions in the acquired 17014659 archive; cannot rank methods.",
                 "Current notebook fraction .05 implies 160000/400 train/validation; saved output is 64000/160.",
                 "No Gaussian smoothing applied to numeric results or plots."],
        paper_reproduced=False)
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    run = dict(status="passed", command=sys.argv, training_performed=False,
        source_commit="b1affcb7c6033c2c6a18d5e772130c730afae471",
        source_url="https://github.com/amanuelanteneh/ensemble-param-est",
        data_url="https://doi.org/10.5281/zenodo.8305509",
        notebook="train_2d_ensemble.ipynb", notebook_cells=[1, 2, 13, 14, 15, 16, 18],
        hashes={"cache": sha(args.cache), "labels": sha(args.labels),
                "notebook": sha(args.source / "train_2d_ensemble.ipynb"),
                "loss": sha(args.source / "ml/loss.py")}, members=members,
        platform=platform.platform(), wall_seconds=time.perf_counter() - started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                       (1 if sys.platform == "darwin" else 1024),
        scope="Author cached two-parameter Bayes results reaggregation with explicit RMSE conventions",
        paper_reproduced=False)
    (args.output / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps({k: v for k, v in metrics.items() if k != "records"}), flush=True)


if __name__ == "__main__":
    main()
