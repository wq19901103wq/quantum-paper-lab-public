"""Fresh Optuna searches for Anteneh Figs. 3–5. This module never opens the test set."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
from multiprocessing import get_context
from pathlib import Path
import subprocess

import numpy as np
import optuna
import torch

import ensemble_one_parameter as base
from ensemble_two_parameter import histogram_forward, KERNEL, save_json, SOURCE

ROOT = base.DIRECTION/"results/ensemble-selection-20261221"
SEEDS = (260121, 260122, 260123)
NOISE = {"clean": (0., 0.), "feature": (.76, 0.), "label": (0., .52)}


def verify():
    info = json.loads((ROOT/"source.json").read_text())
    for folder, key in [(SOURCE, "source"), (base.DATA, "training")]:
        for name, digest in info[key].items():
            if base.sha(folder/name) != digest:
                raise ValueError(f"wrong input: {name}")


def data(condition, split):
    x, y = [np.load(base.DATA/f"{split}_{k}_1D.npy") for k in ("data", "labels")]
    feature, label = NOISE[condition]
    if feature:
        x = base.noisy_array(x, feature, 42, True)
    if label:
        y = base.noisy_array(y, label, 42, False)
    n = {"train": 32000, "val": 8000}[split]
    if x.shape != (n, 48) or y.shape != (n,):
        raise ValueError("expected the published 1D split")
    return torch.from_numpy(x).float(), torch.from_numpy(y[:, None]).float()


def propose(trial):
    # ml/types.py in the published suggestion order, with Table I's upper bound.
    return dict(num_bins=trial.suggest_int("num_bins", 200, 710, step=10),
                train_loss_function=trial.suggest_categorical("training_loss_function", ["msle", "rmse"]),
                lr=trial.suggest_float("lr", 1e-5, .005, log=True),
                beta1=trial.suggest_float("beta1", .8, .999),
                beta2=trial.suggest_float("beta2", .8, .999),
                num_epochs=trial.suggest_int("num_epochs", 50, 500, step=5),
                batch_size=trial.suggest_categorical("batch_size", [2**n for n in range(6, 12)]),
                dropout=trial.suggest_float("dropout", 0., .2, step=.05),
                patience=trial.suggest_int("patience", 4, 10),
                hidden_layer_sizes="[100, 50, 30]", activation="relu", weight_decay=0)


def fit(params, seed, splits, kernel, path, trial=None, duration=None):
    from ml.loss import MSLELoss, RMSELoss
    x, y, vx, vy = splits
    member = trial is None
    torch.manual_seed(seed)
    net = base.network(params, member)
    layer = net.hidden_layers[0]
    check = base.probe(layer, x[:16], kernel)
    layer.forward = histogram_forward(layer, kernel)
    batch = params["batch_size"]
    opt = torch.optim.Adam(net.parameters(), lr=params["lr"], betas=(params["beta1"], params["beta2"]))
    metric = RMSELoss()
    loss_fn = torch.nn.GaussianNLLLoss() if member else (
        MSLELoss() if params["train_loss_function"] == "msle" else metric)
    history, best, stale = [], math.inf, 0
    end = "budget"
    maximum = duration if member else params["num_epochs"]
    for epoch in range(1, maximum+1):
        net.train()
        for ix in torch.randperm(len(x)).split(batch):
            opt.zero_grad(set_to_none=True)
            out = net(x[ix])
            loss = loss_fn(out[:, :1], y[ix], out[:, 1:]) if member else loss_fn(out, y[ix])
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            prediction = torch.cat([net(b)[:, :1] for b in vx.split(512)])
            value = metric(prediction, vy).item()
        if not math.isfinite(value):
            raise ValueError((path, epoch, value))
        history.append(value)
        if not member:
            if value < best:
                best, stale = value, 0
            else:
                stale += 1
            if stale >= params["patience"]:
                end = "early"
                break
            trial.report(value/len(vx), step=epoch)
            if trial.should_prune():
                end = "pruned"
                break
    if end != "pruned":
        torch.save(net.state_dict(), path)
    return dict(seed=seed, stop=end, epochs=len(history), updates=len(history)*math.ceil(len(x)/batch),
                validation_rmse=history, params=params, probe=check,
                weights_sha256=None if end == "pruned" else base.sha(path))


def search(job):
    condition, seed, work = job
    folder = work/f"{condition}-{seed}"
    folder.mkdir(exist_ok=True)
    base.setup_worker()
    base.CACHE = work
    kernel = base.load_kernel()
    splits = (*data(condition, "train"), *data(condition, "val"))
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=seed),
                                pruner=optuna.pruners.MedianPruner(n_startup_trials=10))
    trials, members = [], []

    def trained(name, p, index, **kwargs):
        file = folder/(name+".json")
        path = file.with_suffix(".pt")
        model_seed = seed*1000+index
        if file.exists():
            row = json.loads(file.read_text())
            if row["seed"] != model_seed or p != row["params"] or (
                    row["stop"] != "pruned" and base.sha(path) != row["weights_sha256"]):
                raise ValueError("incompatible cached run")
            if "trial" in kwargs:
                # Reconstruct the exact sequence of intermediate reports for the pruner.
                for k, y in enumerate(row["validation_rmse"], 1):
                    if k == row["epochs"] and row["stop"] == "early":
                        break
                    kwargs["trial"].report(y/8000, step=k)
                    if kwargs["trial"].should_prune() != (k == row["epochs"] and row["stop"] == "pruned"):
                        raise ValueError("pruning changed")
            elif row["epochs"] != kwargs["duration"]:
                raise ValueError("ensemble duration changed")
        else:
            row = fit(p, model_seed, splits, kernel, path, **kwargs)
            save_json(file, row)
        print(condition, seed, name, row["stop"], row["epochs"], row["validation_rmse"][-1], flush=True)
        return row

    def objective(trial):
        i = trial.number
        row = trained(f"trial-{i:02}", propose(trial), i, trial=trial)
        trials.append(row)
        if row["stop"] == "pruned":
            raise optuna.TrialPruned()
        return row["validation_rmse"][-1]/8000

    study.optimize(objective, n_trials=20)
    winner = study.best_trial.number
    cfg = trials[winner]
    for i in range(10):
        members.append(trained(f"member-{i:02}", cfg["params"], 100+i, duration=cfg["epochs"]))
    save_json(folder/"selection.json", dict(condition=condition, seed=seed, winner=winner,
                                            trials=trials, members=members))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=9)
    args = parser.parse_args()
    verify()
    work = args.work.resolve()
    work.mkdir(exist_ok=True, parents=True)
    spec = dict(inputs=base.sha(ROOT/"source.json"), trainer=base.sha(Path(__file__)),
                kernel=base.sha(KERNEL), torch=torch.__version__, optuna=optuna.__version__, numpy=np.__version__)
    manifest = work/"manifest.json"
    if manifest.exists() and json.loads(manifest.read_text()) != spec:
        raise ValueError("use a new work directory")
    save_json(manifest, spec)
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", str(KERNEL), "-o", str(work/"histogram.so")], check=True)
    jobs = [(c, seed, work) for seed in SEEDS for c in NOISE]
    with ProcessPoolExecutor(args.workers, mp_context=get_context("spawn")) as pool:
        list(pool.map(search, jobs))
