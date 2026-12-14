"""Test the full-budget Fig. 3 retraining on the authors' archived photon records."""
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from ensemble_author_inference import sha
from ensemble_one_parameter import DATA, TEST, RESULT, SEED, setup_worker, network, load_kernel
from ensemble_two_parameter import KERNEL, SOURCE, histogram_forward, save_json

REFERENCE = RESULT.parent / "ensemble-author-test-20261102"
BOUNDS = RESULT.parent / "ensemble-author-crb-20261102/curves.npz"
PAPER_PANELS = ["paper-ensemble_vs_single.png", "paper-biases.png"]


def read(path):
    return json.loads(path.read_text())


def load_runs(plan, result=RESULT, seed=SEED):
    candidates, members = [], []
    winner = plan["winner"]
    weights = {}
    for prefix, configs, offset in [
        ("trial", plan["trials"], 0),
        ("member", [plan["trials"][winner]] * plan["members"], 100),
    ]:
        for i, cfg in enumerate(configs):
            name = f"{prefix}-{i:02}"
            run = read(result / f"{name}.json")
            digest = sha(result / f"{name}.pt")
            assert digest == run["weights_sha256"] and run["seed"] == seed + offset + i
            assert run.get("condition", "clean") == plan.get("condition", "clean")
            assert run["trial"] == cfg["trial"] and run["epochs"] == len(run["history"]) == cfg["epochs"]
            assert run["updates"] == run["epochs"] * ((32000 + run["batch"] - 1) // run["batch"])
            assert run["history"][-1][2] == run["final_val_rmse"]
            weights[name] = digest
            (members if prefix == "member" else candidates).append(run)
    ranking = sorted((i for i, t in enumerate(plan["trials"]) if t["author_completed"]),
                     key=lambda i: candidates[i]["final_val_rmse"])
    assert len(ranking) == sum(t["author_completed"] for t in plan["trials"]) and len(members) == 10
    budget = {"trial_epochs": sum(r["epochs"] for r in candidates),
              "member_epochs": sum(r["epochs"] for r in members),
              "trial_updates": sum(r["updates"] for r in candidates),
              "member_updates": sum(r["updates"] for r in members)}
    if plan.get("condition", "clean") == "clean":
        assert (budget["trial_epochs"], budget["member_epochs"]) == (1342, 1460)
    return ranking, candidates, budget, weights


def load_model(name, params, is_member, result):
    model = network(params, is_member)
    model.load_state_dict(torch.load(result / f"{name}.pt", weights_only=True, map_location="cpu"))
    return model.eval()


@torch.inference_mode()
def predict(plan, local_winner, x, result=RESULT, *, single_result=None, kernel=None):
    from ml.models import DeepEnsemble
    chosen = plan["winner"]
    params = plan["trials"][chosen]["params"]
    if single_result is None:
        single_result = result
    single = load_model(f"trial-{chosen:02}", params, False, single_result)
    members = [load_model(f"member-{i:02}", params, True, result) for i in range(plan["members"])]
    ensemble = DeepEnsemble(members).eval()
    tests = {"single": single, "ensemble": lambda batch: ensemble(batch)[0]}
    nets = [single, *members]
    if local_winner != chosen:
        best = load_model(f"trial-{local_winner:02}", plan["trials"][local_winner]["params"], False, single_result)
        tests["validation_selected_single"] = best
        nets.append(best)
    probe = torch.from_numpy(np.array(x[:, :6]).reshape(-1, 48)).float()
    if kernel is None:
        kernel = load_kernel()
    errors = []
    for net in nets:
        original = net(probe)
        layer = net.hidden_layers[0]
        layer.forward = histogram_forward(layer, kernel)
        errors.append((net(probe) - original).abs().max().item())
    assert max(errors) < 2e-5, errors
    out = {method: np.empty(x.shape[:2], dtype=np.float32) for method in tests}
    for i, records in enumerate(x):
        batches = torch.from_numpy(np.array(records)).float().split(512)
        for method, estimator in tests.items():
            out[method][i] = torch.cat([estimator(batch) for batch in batches]).reshape(-1).numpy()
    assert all(np.isfinite(v).all() for v in out.values())
    return out, errors


def comparison(labels, paper, local):
    diff = local - paper
    worst = int(np.argmax(np.abs(diff)))
    return dict(reference_mean=float(paper.mean()), retrained_mean=float(local.mean()),
                mean_difference=float(diff.mean()), mean_absolute_difference=float(abs(diff).mean()),
                max_absolute_difference=float(abs(diff[worst])), worst_delta=float(labels[worst]),
                worst_reference=float(paper[worst]), worst_retrained=float(local[worst]),
                worst_signed_difference=float(diff[worst]))


def plot(labels, reference, local, bound):
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.4), layout="constrained",
                             gridspec_kw={"width_ratios": [1, 1.12, 1]})
    colors = {"single": "#237a48", "ensemble": "#352f2b"}
    for row, (metric, title) in enumerate([("rmse", "RMSE"), ("bias", "Bias")]):
        orig, overlay, diff = axes[row]
        orig.imshow(plt.imread(RESULT / PAPER_PANELS[row]))
        orig.axis("off")
        orig.set_title(f"Paper Fig. 3{'ab'[row]}")
        for method, color in colors.items():
            base, new = reference[method][metric], local[method][metric]
            overlay.plot(labels, base, "--", color=color, lw=1.5, label=f"{method.capitalize()}, published weights")
            overlay.plot(labels, new, "-", color=color, lw=1.8, label=f"{method.capitalize()}, retrained")
            diff.plot(labels, new-base, ".-", color=color, label=method.capitalize())
        overlay.plot(labels, reference["bayes"][metric], color="#3878ad", lw=1, label="Bayes, 500-point grid")
        if metric == "rmse":
            overlay.plot(labels[1:], bound[1:], ":", color="#b55812", label="Bayes SD bound (reference)")
        else:
            overlay.axhline(0, color="0.6", lw=.6)
        diff.axhline(0, color="0.5", lw=.8)
        overlay.set_title(f"{title} on the original test records")
        diff.set_title("Retrained minus published weights")
        for ax in [overlay, diff]:
            ax.set(xlabel=r"Detuning $\Delta/\gamma$", ylabel=f"{title} / γ" if ax is overlay else f"Difference in {title} / γ")
            ax.grid(alpha=.16)
            ax.legend(fontsize=8, frameon=False)
    fig.savefig(RESULT / "comparison.png", dpi=160)
    plt.close(fig)


def main():
    setup_worker()
    plan = read(RESULT / "training-plan.json")
    ranking, trials, budget, weights = load_runs(plan)
    old_run = read(REFERENCE / "run.json")
    data_path = TEST / "validation-trajectories-1D-delta-nsets-10000.npy"
    label_path = TEST / "validation-deltas-1D-delta-nsets-10000.npy"
    assert sha(data_path) == old_run["input_hashes"]["data"]
    assert sha(label_path) == old_run["input_hashes"]["labels"]
    x, labels = np.load(data_path, mmap_mode="r"), np.load(label_path).reshape(-1)
    assert x.shape == (40, 10000, 48)
    np.testing.assert_allclose(labels, np.linspace(0, 2.1, 40), rtol=1e-7)
    preds, probes = predict(plan, ranking[0], x)
    local = {}
    for method, pred in preds.items():
        err = pred.astype(np.float64) - labels[:, None]
        local[method] = {"rmse": np.sqrt(np.mean(err**2, axis=1) + 1e-8), "bias": err.mean(axis=1)}
    np.savez_compressed(RESULT / "predictions.npz", delta=labels, **preds)

    records = read(REFERENCE / "metrics.json")["records"]
    np.testing.assert_array_equal(labels, [r["delta"] for r in records])
    assert all(r["samples"] == 10000 for r in records)
    reference = {}
    for method in ["single", "ensemble", "bayes"]:
        rmse = np.array([r["methods"][method]["rmse"] for r in records])
        reference[method] = {"rmse": np.sqrt(rmse**2 + 1e-8),
                             "bias": np.array([r["methods"][method]["bias"] for r in records])}
    metrics = {}
    for method, logged in plan["author_test_rmse"].items():
        np.testing.assert_allclose(reference[method]["rmse"].mean(), logged, atol=5e-8, rtol=0)
        metrics[method] = {metric: comparison(labels, ref, local[method][metric])
                           for metric, ref in reference[method].items()}
        metrics[method]["logged_rmse_mean"] = logged
        metrics[method]["difference_from_logged_rmse"] = float(local[method]["rmse"].mean() - logged)

    rows = []
    for i, delta in enumerate(labels):
        row = {"delta": float(delta), "n": 10000}
        for method in ["single", "ensemble"]:
            row[method] = {k: {"published_weights": float(v[i]), "retrained": float(local[method][k][i]),
                                "difference": float(local[method][k][i]-v[i])}
                           for k, v in reference[method].items()}
        row["bayes_reused"] = {k: float(v[i]) for k, v in reference["bayes"].items()}
        rows.append(row)
    chosen = plan["winner"]
    selected = local.get("validation_selected_single", local["single"])
    rank = [{"trial": i, "local_validation_rmse": trials[i]["final_val_rmse"],
             "author_validation_rmse": plan["trials"][i]["author_val_rmse"]} for i in ranking]
    with np.load(BOUNDS) as bounds:
        np.testing.assert_array_equal(labels, bounds["delta"])
        plot(labels, reference, local, bounds["bayes_std_bound"])
    save_json(RESULT / "metrics.json", dict(
        paper_version="arXiv:2509.10756v3, Fig. 3a/b", units="gamma",
        reference="Publication's MLflow for mean RMSE. Published weights on identical records for both pointwise curves.",
        metric="sqrt(mean squared error + 1e-8) and mean(prediction - detuning) at each detuning; 40 equally weighted settings",
        comparison=metrics, records=rows,
        bayes_reused_mean_rmse=float(reference["bayes"]["rmse"].mean()),
        lower_ensemble_rmse_points={k: int((c["ensemble"]["rmse"] < c["single"]["rmse"]).sum())
                                    for k, c in [("published_weights", reference), ("retrained", local)]},
        local_selection=dict(published_trial=chosen, ranking=rank,
                             selected_single_test_mean_rmse=float(selected["rmse"].mean())),
        max_network_forward_difference=max(probes)))
    script_dir = Path(__file__).resolve().parent.relative_to(Path.cwd())
    run = dict(status="passed", training_performed=True, paper_reproduced=False,
               scope="Noiseless one-parameter Fig. 3, candidates and ten ensemble members from scratch",
               paper_version="https://arxiv.org/html/2509.10756v3#S3.F3",
               author_repository=old_run["source_url"], source_commit=old_run["source_commit"],
               archive=old_run["model_archive"], test_archive=old_run["test_archive"],
               physics="TLS H=delta*sigma_dag*sigma+omega*(sigma+sigma_dag), L=sigma, gamma=omega=1",
               train=32000, validation=8000, test_shape=list(x.shape), train_delta=[0, 5], test_delta=[0, 2.1],
               budget=budget, candidate_count=len(trials), complete_candidate_count=len(ranking),
               chosen_trial=chosen, ensemble_members=plan["members"], epochs_per_member=146, batch_per_member=128,
               selection="Replay archived candidate parameters and stopping/pruning epochs. Rank full candidates by final validation RMSE. Main panel fixes the published configuration, on both sides; selection never uses test data.",
               seed_rule="20261210 + trial; 20261210 + 100 + member. Full shuffled training set for each member.",
               precision="CPU float32 with compiled Gaussian histogram; authors used mixed precision. Fresh random starts and batch order.",
               baselines="Single network retrained. Bayesian posterior means and estimator-specific Bayes SD bound reused from existing calculations on these records. No original 1D Bayes cache available.",
               input_sha256={p.name: sha(p) for p in [*sorted(DATA.glob("*_1D.npy")), data_path, label_path]},
               source_sha256={f: sha(SOURCE / f) for f in ["ml/models.py", "ml/layers.py", "ml/loss.py", "ml/train.py", "ml/tune.py", "ml/eval.py", "train_nn.ipynb", "ensemble_train.ipynb", "plots.ipynb"]},
               weights_sha256=weights, paper_figure_sha256={f: sha(RESULT / f) for f in PAPER_PANELS},
               reference_metrics_sha256=sha(REFERENCE / "metrics.json"), reference_bounds_sha256=sha(BOUNDS),
               training_plan_sha256=sha(RESULT / "training-plan.json"), kernel_sha256=sha(KERNEL),
               predictions_sha256=sha(RESULT / "predictions.npz"), per_model_forward_probe_max=probes,
               probe_records_per_delta=6, platform=platform.platform(), torch=torch.__version__, numpy=np.__version__,
               execution_note="Initial worker startup failed at OpenMP shared-memory initialization; successful run used native arm64 Python, one thread per worker.",
               command=["python", f"{script_dir}/ensemble_one_parameter_compare.py"],
               commands=[f"python {script_dir}/ensemble_one_parameter.py --workers 6",
                         f"python {script_dir}/ensemble_one_parameter_compare.py"])
    save_json(RESULT / "run.json", run)
    print(json.dumps(metrics, indent=2), flush=True)


if __name__ == "__main__":
    main()
