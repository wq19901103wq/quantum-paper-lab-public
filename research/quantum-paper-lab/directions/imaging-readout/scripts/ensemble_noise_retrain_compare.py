"""Compare the independently trained one-parameter networks with paper Figs. 4 and 5."""
import argparse
import platform
from pathlib import Path

import numpy as np
import torch

import ensemble_one_parameter as train
from ensemble_one_parameter_compare import comparison, load_runs, plt, predict, read, sha
from ensemble_two_parameter import KERNEL, SOURCE, save_json


PANELS = {
    "feature": [("4", "rmse", "ensemble_vs_single_x_noise")],
    "label": [("5a", "rmse", "ensemble_vs_single_y_noise"), ("5b", "variance", "vars_noise_y")],
}
NETWORKS = ("single", "ensemble")


def plot(result, condition, labels, rows, baselines):
    panels = PANELS[condition]
    fig, axes = plt.subplots(len(panels), 3, figsize=(15, 4.5 * len(panels)),
                             squeeze=False, layout="constrained")
    for (number, metric, filename), (original, overlay, diff) in zip(panels, axes):
        original.imshow(plt.imread(result / f"paper-{filename}.png"))
        original.axis("off")
        original.set_title(f"Paper Fig. {number}")
        for method, color in zip(NETWORKS, ["#278053", "#352c71"]):
            values = [row[method][metric] for row in rows]
            for key, style, name in [("published_weights", "--", "published"), ("retrained", "-", "retrained")]:
                overlay.plot(labels, [v[key] for v in values], style, color=color,
                             lw=1.8, label=f"{method.capitalize()}, {name}")
            diff.plot(labels, [v["difference"] for v in values], ".-", color=color, label=method.capitalize())
        if metric == "rmse":
            overlay.plot(labels, baselines["bayes_clean_500"], color="#7b8590", lw=1.3, label="Bayes, clean input")
            if condition == "feature":
                overlay.plot(labels, baselines["bayes_noisy_100"], color="#b76009", lw=1.3, label="Bayes, jittered input")
            else:
                overlay.axhline(0.52, color="#b76009", linestyle=":", label=r"Label noise $\sigma_y=0.52$")
        ylabel = r"RMSE / $\gamma$" if metric == "rmse" else r"Estimator variance ($\gamma=1$)"
        overlay.set_title("Published weights and independent retraining")
        diff.set_title("Retrained minus published weights")
        diff.axhline(0, color="0.55", lw=.8)
        for ax in [overlay, diff]:
            ax.set(xlabel=r"Detuning $\Delta/\gamma$", ylabel=ylabel if ax is overlay else f"Difference in {ylabel}")
            ax.grid(alpha=.17)
            ax.legend(fontsize=8, frameon=False)
    fig.savefig(result / "comparison.png", dpi=160)
    plt.close(fig)


def main(condition):
    train.setup_worker(condition)
    result = train.RESULT
    plan = read(result / "training-plan.json")
    assert plan == train.plan()
    ranking, trials, budget, weights = load_runs(plan, result, train.SEED)
    chosen = plan["winner"]
    config = plan["trials"][chosen]
    reference_dir = result.parent / f"ensemble-{condition}-noise-20261102"
    prior = read(reference_dir / "run.json")
    identity = prior["identity"]
    assert identity["condition"] == condition and identity["points"] == 40 and identity["samples_per_point"] == 10000
    assert plan["noise"] == dict(feature=identity["feature_sigma"], label=identity["training_label_sigma"], seed=identity["noise_seed"])
    records = read(reference_dir / "metrics.json")["records"]
    data_file = train.TEST / "validation-trajectories-1D-delta-nsets-10000.npy"
    label_file = train.TEST / "validation-deltas-1D-delta-nsets-10000.npy"
    assert {"data": sha(data_file), "labels": sha(label_file)} == identity["data_hashes"]
    x = np.load(data_file, mmap_mode="r")
    labels = np.load(label_file).reshape(-1)
    assert x.shape == (40, 10000, 48) and all(r["samples"] == 10000 for r in records)
    np.testing.assert_array_equal(labels, [r["delta"] for r in records])
    np.testing.assert_allclose(labels, np.linspace(0, 2.1, 40), rtol=1e-7)
    if condition == "feature":
        x = train.noisy_array(x, identity["feature_sigma"], identity["noise_seed"], True).astype(np.float32)
    predictions, probes = predict(plan, ranking[0], x, result)
    np.savez_compressed(result / "predictions.npz", delta=labels, **predictions)

    local = {}
    for method, prediction in predictions.items():
        values = prediction.astype(np.float64)
        local[method] = {"rmse": np.sqrt(((values - labels[:, None])**2).mean(axis=1) + 1e-8),
                         "variance": values.var(axis=1)}
    baselines = {"bayes_clean_500": [r["methods"]["bayes_clean_500"]["rmse"] for r in records]}
    if condition == "feature":
        baselines["bayes_noisy_100"] = [r["methods"]["bayes_noisy_100"]["rmse"] for r in records]
    rows = [dict(delta=float(d), samples=10000, bayes_rmse={k: v[i] for k, v in baselines.items()})
            for i, d in enumerate(labels)]
    summary, paper = {}, {}
    for method in NETWORKS:
        summary[method], paper[method] = {}, {}
        for row in rows:
            row[method] = {}
        for _, metric, _ in PANELS[condition]:
            reference = np.array([r["methods"][method][metric] for r in records])
            actual = local[method][metric]
            if metric == "rmse":
                reference = np.sqrt(reference**2 + 1e-8)
                logged = plan["author_test_rmse"][method]
                np.testing.assert_allclose(reference.mean(), logged, rtol=0, atol=5e-8)
                summary[method]["author_logged_rmse"] = logged
                summary[method]["difference_from_logged_rmse"] = float(actual.mean() - logged)
            paper[method][metric] = reference
            summary[method][metric] = comparison(labels, reference, actual)
            for row, base, new in zip(rows, reference, actual):
                row[method][metric] = dict(published_weights=float(base), retrained=float(new), difference=float(new-base))
    counts = {}
    for name, curves in [("published_weights", paper), ("retrained", local)]:
        counts[name] = {f"ensemble_lower_{metric}": int((curves["ensemble"][metric] < curves["single"][metric]).sum())
                        for _, metric, _ in PANELS[condition]}
        if condition == "label":
            counts[name]["rmse_below_label_sigma"] = {m: int((curves[m]["rmse"] < plan["noise"]["label"]).sum()) for m in NETWORKS}
    plot(result, condition, labels, rows, baselines)
    selected = local.get("validation_selected_single", local["single"])
    save_json(result / "metrics.json", dict(
        paper="arXiv:2509.10756v3", panels=[n for n, _, _ in PANELS[condition]], condition=condition,
        metric="RMSE = sqrt(mean squared error + 1e-8) per detuning; average all 40 points equally. "
               "Fig. 5b uses the population variance of the estimated detuning across the 10000 test trajectories at each detuning.",
        reference="MLflow for mean network RMSE; released weights for pointwise RMSE and estimator variance. "
                  "Bayesian reference curves reuse earlier same-record integration without RMSE smoothing.",
        comparison=summary, counts=counts, records=rows, bayes_mean_rmse={k: float(np.mean(v)) for k, v in baselines.items()},
        local_selection=dict(author_trial=chosen, ranking=[dict(trial=i, validation_rmse=trials[i]["final_val_rmse"]) for i in ranking],
                             selected_single_test_mean_rmse=float(selected["rmse"].mean()))))
    source_files = ["ml/models.py", "ml/layers.py", "ml/loss.py", "ml/data.py", "ml/train.py", "ml/eval.py",
                    "ml/tune.py", "ensemble_train.ipynb", "train_nn.ipynb", "plots.ipynb"]
    directory = Path(__file__).resolve().parent.relative_to(Path.cwd())
    save_json(result / "run.json", dict(
        status="passed", training_performed=True, paper_reproduced=False, condition=condition,
        scope=f"Independent training of 1D networks for Fig. {PANELS[condition][0][0][0]}",
        paper_version=f"{prior['paper_version']}#S3.F{PANELS[condition][0][0][0]}", source_url=prior["source_url"],
        source_commit=prior["source_commit"], model_archive=prior["model_archive"], test_archive=prior["test_archive"],
        parent_id=plan["parent_id"], ensemble_id=plan["ensemble_id"],
        physics="Two-level photon-counting model, gamma=Omega=1, 48 interarrival times, train detuning [0,5], test [0,2.1].",
        train=32000, validation=8000, test_shape=list(x.shape), noise=plan["noise"],
        test_condition="Jitter on waiting times, floor 0.001" if condition == "feature" else "Clean test trajectories and labels",
        candidate_count=len(trials), complete_candidate_count=len(ranking), chosen_trial=chosen, members=plan["members"],
        epochs_per_member=config["epochs"], batch_per_member=int(config["params"]["batch_size"]), budget=budget,
        selection="Replayed 20 archived candidates and actual stopping/pruning epochs. Main comparison fixes the published trial. "
                  "Supplementary single network selected by final validation RMSE among author-completed candidates.",
        seed_rule=f"{train.SEED} + trial index or 100 + member index (added to base seed); independent initialization and shuffling.",
        precision="CPU float32 Gaussian histogram with compiled kernel; paper training used GPU mixed precision.",
        input_sha256={p.name: sha(p) for p in [*sorted(train.DATA.glob('*_1D.npy')), data_file, label_file]},
        source_sha256={s: sha(SOURCE / s) for s in source_files}, kernel_sha256=sha(KERNEL),
        reference_metrics_path=str(reference_dir.relative_to(result.parent) / "metrics.json"),
        reference_metrics_sha256=sha(reference_dir / "metrics.json"), training_plan_sha256=sha(result / "training-plan.json"),
        weights_sha256=weights, paper_figure_sha256={p.name: sha(p) for p in result.glob("paper-*.png")},
        predictions_sha256=sha(result / "predictions.npz"), per_model_forward_probe_max=probes, probe_records_per_delta=6,
        platform=platform.platform(), torch=torch.__version__, numpy=np.__version__,
        command=["python", f"{directory}/{Path(__file__).name}", "--condition", condition],
        training_command=["python", f"{directory}/ensemble_one_parameter.py", "--condition", condition]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", choices=PANELS, required=True)
    main(parser.parse_args().condition)
