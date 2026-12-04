"""Reuse saved author-model predictions for the archive Fig. 2e loss curves."""
import argparse
import hashlib
import json
from pathlib import Path
import platform

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec
import numpy as np
import statsmodels
from statsmodels.stats.proportion import proportion_confint

ROOT = Path(__file__).resolve().parents[1]
METHODS = dict(mle="MLE", ml="ML", hybrid="Hybrid",
               noerasure="Hybridbare", mle_noerasure="MLEbare")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--notebook", type=Path, default=ROOT /
        ".upstream/surface-code-15685795/Zenodo/SurfaceCodeData/SurfaceCodeAnalysis.ipynb")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists; choose a new directory")
    notebook = json.loads(args.notebook.read_text())
    ns = dict(np=np, plt=plt, gridspec=gridspec, proportion_confint=proportion_confint)
    inputs, counts = {}, {}
    for distance in (5, 3):
        chunks = {name: [] for name in ["num_losses", *METHODS]}
        ties = dict.fromkeys(METHODS.values(), 0)
        for basis in ("X", "Z"):
            for corner in ([""] if distance == 5 else ["ll", "lr", "ul", "ur"]):
                group = f"d{distance}-{basis}" + (f"-{corner}" if corner else "")
                path = args.results / f"{group}-predictions.npz"
                inputs[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
                with np.load(path, allow_pickle=False) as data:
                    chunks["num_losses"].append(data["num_losses"])
                    for name, method in METHODS.items():
                        chunks[name].append((data[method] > .5).astype(int))
                        ties[method] += int(np.count_nonzero(data[method] == .5))
        for name, values in chunks.items():
            suffix = name if name == "num_losses" else f"{name}_logical_prob"
            ns[f"d{distance}_{suffix}"] = np.concatenate(values)
        counts[f"d{distance}"] = dict(records=len(ns[f"d{distance}_num_losses"]), ties=ties)

    for index in (3, 25, 26, 27):
        exec("".join(notebook["cells"][index]["source"]), ns)
    args.output.mkdir(parents=True)
    for extension in ("png", "svg"):
        ns["fig"].savefig(args.output / f"figure-2e-author.{extension}", dpi=180, bbox_inches="tight")
    plt.close(ns["fig"])
    original_plot = "".join(notebook["cells"][27]["source"])
    old = "d3_noerasure_log_prob_cdf_err, d5_mle_log_prob_cdf_err"
    assert original_plot.count(old) == 1
    exec(original_plot.replace(old, "d3_noerasure_log_prob_cdf_err, d3_mle_log_prob_cdf_err"), ns)
    for extension in ("png", "svg"):
        ns["fig"].savefig(args.output / f"figure-2e-band-corrected.{extension}", dpi=180, bbox_inches="tight")
    plt.close(ns["fig"])

    curves, samples = {}, []
    for distance in (5, 3):
        prefix = f"d{distance}"
        thresholds = ns[f"{prefix}_loss_fraction_thresholds"]
        # searchsorted reproduces the original last <= threshold index and excluded endpoint.
        retained = np.searchsorted(ns[f"{prefix}_cumulative_loss_fraction"], thresholds, side="right") - 1
        curves[f"{prefix}_mean_loss_fraction_threshold"] = thresholds
        curves[f"{prefix}_retained_records"] = retained
        order = ns[f"{prefix}_array_order"][ns[f"{prefix}_loss_order"]]
        for name, method in METHODS.items():
            p = ns[f"{prefix}_{name}_log_prob_cdf"]
            err = ns[f"{prefix}_{name}_log_prob_cdf_err"]
            # Independent count-based aggregation checks every curve point.
            cumulative_errors = np.cumsum(ns[f"{prefix}_{name}_logical_prob"][order])
            np.testing.assert_allclose(p, cumulative_errors[retained - 1] / retained, atol=0, rtol=0)
            curves[f"{prefix}_{method}_shot_error"] = p
            curves[f"{prefix}_{method}_lepr"] = .5 * (1 - (1 - 2*p)**.25)
            curves[f"{prefix}_{method}_lepr_interval_errors"] = .25 * (1-2*p[:, None])**(-.75) * err
        for target in (0., .01, .02, float(thresholds[-1])):
            index = int(np.argmin(abs(thresholds-target)))
            row = dict(distance=distance, grid_index=index, mean_loss_percent=100*float(thresholds[index]),
                       retained_records=int(retained[index]),
                       lepr_percent={method: 100*float(curves[f"{prefix}_{method}_lepr"][index])
                                     for method in METHODS.values()})
            samples.append(row)
            print(json.dumps(row), flush=True)
    np.savez_compressed(args.output / "curves.npz", **curves)
    metadata = dict(task="author_archive_figure_2e_reaggregation", executed_author_cells=[3, 25, 26, 27],
        source_results=str(args.results), source_notebook=str(args.notebook), input_sha256=inputs,
        notebook_sha256=hashlib.sha256(args.notebook.read_bytes()).hexdigest(),
        versions=dict(python=platform.python_version(), numpy=np.__version__, statsmodels=statsmodels.__version__),
        model_inference_performed=False, training_steps=0, new_simulation_shots=0,
        random_seed=10, threshold="score > 0.5 is error", grouping="pooled configurations",
        interval=dict(method="beta", alpha=.6827/2, nominal_coverage=1-.6827/2,
                      propagation="linear derivative to LEPR"),
        loss_unit="lost measurement slots / all measurement slots (121 or 41)",
        original_slice="[:threshold_idx]; last point retains N-1 records",
        band_correction="only d3 MLE band references d3 instead of d5; no point estimates changed",
        counts=counts, samples=samples)
    (args.output / "figure-2e.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
