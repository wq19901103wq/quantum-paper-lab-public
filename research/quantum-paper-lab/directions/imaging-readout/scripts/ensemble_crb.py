"""Reconstruct Fig. 3 statistical bounds on the archived 400,000 trajectories.

Calls the predecessor author's bias-derivative function from its notebook and
the current author's waiting-time density. Does not retrain or rerun inference.
The original plotted sqrt(variance bound) is distinct from a biased RMSE bound.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import platform
import resource
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal
from scipy.interpolate import CubicSpline

def sha(path):
    """Hash large inputs without importing the inference framework."""
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def notebook_functions(path, names, namespace):
    """Import only named function definitions, not notebook downloads or jobs."""
    cells = json.loads(path.read_text())["cells"]
    found = {}
    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        source = "".join(cell["source"])
        try:
            tree = ast.parse(source)
        except SyntaxError:  # IPython magics are unrelated to these functions.
            continue
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name in names:
                found[node.name] = node
    if set(found) != set(names):
        raise ValueError(f"Missing notebook functions: {set(names) - set(found)}")
    module = ast.Module(body=list(found.values()), type_ignores=[])
    exec(compile(module, str(path), "exec"), namespace)
    return {name: namespace[name] for name in names}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "predecessor", "data", "predictions", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    spec = importlib.util.spec_from_file_location("author_bayes", args.source / "ml/bayes.py")
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    notebook = args.predecessor / "notebooks/3-Results.ipynb"
    functions = notebook_functions(notebook, ["get_derivative", "der2_trajectory"],
        dict(np=np, signal=signal, CubicSpline=CubicSpline,
             compute_likelihood_analytical=author.compute_likelihood_analytical))
    data = np.load(args.data, mmap_mode="r")
    with np.load(args.predictions) as predictions:
        delta = predictions["delta"]
        estimates = {name: predictions[name + "_mean"] for name in ("single", "ensemble", "bayes")}
    assert data.shape == (40, 10000, 48)
    epsilons = np.array([.0005, .001, .002])
    fisher = np.empty((len(epsilons), len(delta)))
    probes = []
    for k, value in enumerate(delta):
        density = author.compute_waiting_time(data[k], 1., value)
        if not np.all(density > 0) or not np.isfinite(density).all():
            raise ValueError("Invalid density on archived trajectories")
        logp = np.log(density).sum(axis=1)
        for j, epsilon in enumerate(epsilons):
            shifted = author.compute_waiting_time(data[k], 1., value + epsilon)
            if not np.all(shifted > 0) or not np.isfinite(shifted).all():
                raise ValueError("Invalid shifted density")
            score = (np.log(shifted).sum(axis=1) - logp) / epsilon
            fisher[j, k] = np.mean(score**2)
        # Compare vectorized/log-space calculation with the exact notebook body.
        if k in (0, 10, 20, 39):
            expected = functions["der2_trajectory"](value, data[k, 0])
            shifted = author.compute_waiting_time(data[k, 0], 1., value + .001)
            actual = ((np.log(shifted).sum() - logp[0]) / .001)**2
            np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=1e-10)
            probes.append(float(abs(actual - expected)))
    arrays = dict(delta=delta, epsilon=epsilons, fisher_per_48_intervals=fisher,
                  unbiased_std_bound=1 / np.sqrt(fisher[1]))
    records = []
    for name, estimate in estimates.items():
        error = estimate - delta[:, None]
        bias = error.mean(1)
        derivative = functions["get_derivative"](delta, bias)
        std_bound = abs(1 + derivative) / np.sqrt(fisher[1])
        arrays.update({name + "_bias": bias, name + "_bias_derivative": derivative,
                       name + "_std_bound": std_bound,
                       name + "_rmse_bound": np.sqrt(std_bound**2 + bias**2),
                       name + "_rmse": np.sqrt(np.mean(error**2, axis=1)),
                       name + "_std": estimate.std(1)})
    for k, value in enumerate(delta):
        records.append(dict(delta=float(value), fisher=float(fisher[1, k]),
            finite_difference_relative_span=float(np.ptp(fisher[:, k]) / fisher[1, k]),
            regular_interior=bool(value > 0),
            methods={name: {field: float(arrays[name + "_" + field][k])
                           for field in ("bias", "bias_derivative", "std_bound", "rmse_bound", "rmse", "std")}
                     for name in estimates}))
    np.savez_compressed(args.output / "curves.npz", **arrays)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), layout="constrained")
    for name in estimates:
        axes[0].plot(delta, arrays[name + "_rmse"], label=name)
        axes[1].plot(delta, arrays[name + "_bias"], label=name)
    # The endpoint has zero exact score by symmetry, so omit it from regular bounds.
    axes[0].plot(delta[1:], arrays["bayes_std_bound"][1:], "k--", label="Author-style Bayes SD bound")
    axes[2].plot(delta[1:], arrays["ensemble_std"][1:], label="Ensemble SD")
    axes[2].plot(delta[1:], arrays["ensemble_std_bound"][1:], "--", label="Its own SD bound")
    axes[2].plot(delta[1:], arrays["ensemble_rmse"][1:], label="Ensemble RMSE")
    axes[2].plot(delta[1:], arrays["ensemble_rmse_bound"][1:], "--", label="Its own RMSE bound")
    for ax, title in zip(axes, ("Fig. 3(a) convention", "Fig. 3(b) bias", "Supplement: estimator-specific bounds")):
        ax.set(xlabel="Detuning / gamma", title=title)
        ax.grid(alpha=.2)
        ax.legend(fontsize=8)
    axes[0].set_ylabel("Error / gamma")
    axes[1].set_ylabel("Bias / gamma")
    fig.savefig(args.output / "comparison.png", dpi=160)
    fig.savefig(args.output / "comparison.pdf")
    plt.close(fig)
    metrics = dict(records=records, original_epsilon=.001,
        fisher_unit="One complete 48-interval trajectory; do not multiply by 48 again",
        author_notebook_probe_max_abs=max(probes),
        interior_fisher_relative_span_max=float(np.max(np.ptp(fisher[:, 1:], axis=0) / fisher[1, 1:])),
        zero_endpoint_fisher=fisher[:, 0].tolist(),
        caveats=["Original displayed bound is for standard deviation, not biased RMSE.",
                 "Each bias derivative defines an estimator-specific bound.",
                 "At delta=0 the exact score is zero by symmetry; forward differences are not a regular CRB.",
                 "Finite-sample Fisher and smoothed bias derivative are plug-in estimates, not exact inequalities."],
        paper_reproduced=False)
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    run = dict(status="passed", command=sys.argv, training_performed=False,
        source_commit="b1affcb7c6033c2c6a18d5e772130c730afae471",
        predecessor_commit="60f6bf5ccb618581c457b64a13b428be915bc654",
        predecessor_url="https://github.com/CarlosSMWolff/ParamEst-NN",
        notebook_cells=[94, 95, 97, 99],
        hashes={"data": sha(args.data), "predictions": sha(args.predictions), "notebook": sha(notebook)},
        platform=platform.platform(), wall_seconds=time.perf_counter()-started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
        scope="Reconstruction of predecessor Fisher/bias-bound procedure on existing Fig.3 predictions; author cache comparison separate",
        paper_reproduced=False)
    (args.output / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    print(json.dumps({k: v for k, v in metrics.items() if k != "records"}), flush=True)


if __name__ == "__main__":
    main()
