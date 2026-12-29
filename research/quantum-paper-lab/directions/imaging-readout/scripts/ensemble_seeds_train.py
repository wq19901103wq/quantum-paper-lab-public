"""Repeat Anteneh Fig. 5 selection only, using the archived trainer and test split."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path
import platform
import subprocess

import numpy as np
import optuna
import torch

from ensemble_selection_train import KERNEL, ROOT, base, search, verify
from ensemble_seeds import SEEDS


def manifest():
    files = [Path(__file__).with_name(name + ".py") for name in
             ("ensemble_selection_train", "ensemble_one_parameter", "ensemble_two_parameter",
              "ensemble_author_inference")]
    return dict(sha256={f.name: base.sha(f) for f in [ROOT/"source.json", KERNEL, *files]},
                python=platform.python_version(), numpy=np.__version__, optuna=optuna.__version__,
                torch=torch.__version__, device="cpu", precision="float32", seeds=list(SEEDS))


def write(path, data):
    path.write_text(json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n")


def prepare(work, evaluate):
    verify()
    spec = work/"manifest.json"
    if spec.exists():
        if json.loads(spec.read_text()) != manifest():
            raise ValueError("training environment changed")
    elif evaluate or (work.exists() and any(work.iterdir())):
        raise ValueError("missing manifest, use a fresh training directory")
    else:
        work.mkdir(exist_ok=True, parents=True)
        write(spec, manifest())


def train(work, workers):
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", KERNEL, "-o", work / "histogram.so"], check=True)
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        jobs = {seed: pool.submit(search, ("label", seed, work)) for seed in SEEDS}
        for seed, future in jobs.items():
            try:
                future.result()
            except ValueError as exc:
                # The trainer reports a non-finite validation loss as (file, epoch, value).
                info = exc.args[0]
                if not isinstance(info, tuple) or len(info) != 3 or np.isfinite(info[2]):
                    raise
                path, epoch, value = info
                failure = dict(model=path.stem, epoch=epoch, loss=str(value))
                (path.parent / "failure.json").write_text(json.dumps(failure) + "\n")
                print(seed, failure, flush=True)


def replay_failure(work):
    """Compare the two operators through the failed epoch, without saving new weights."""
    from ensemble_selection_train import data, histogram_forward
    from ml.loss import RMSELoss

    folder = work/"label-260126"
    failed = json.loads((folder/"failure.json").read_text())
    if failed != dict(model="member-00", epoch=9, loss="inf"):
        raise ValueError("this diagnostic is specific to the archived failure")
    trials = [json.loads(p.read_text()) for p in sorted(folder.glob("trial-*.json"))]
    best = min((t for t in trials if t["stop"] != "pruned"), key=lambda t: t["validation_rmse"][-1])
    params = best["params"]
    x, y = data("label", "train")
    vx, vy = data("label", "val")
    loss, metric = torch.nn.GaussianNLLLoss(), RMSELoss()
    base.CACHE = work
    result = dict(seed=260126100, winner=best["seed"] % 1000)
    for mode in ("accelerated", "native"):
        torch.manual_seed(result["seed"])
        net = base.network(params, True)
        if mode == "accelerated":
            layer = net.hidden_layers[0]
            layer.forward = histogram_forward(layer, base.load_kernel())
        opt = torch.optim.Adam(net.parameters(), lr=params["lr"], betas=(params["beta1"], params["beta2"]))
        result[mode] = []
        for _ in range(failed["epoch"]):
            net.train()
            for ix in torch.randperm(len(x)).split(params["batch_size"]):
                opt.zero_grad(set_to_none=True)
                pred = net(x[ix])
                loss(pred[:, :1], y[ix], pred[:, 1:]).backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                value = metric(torch.cat([net(b)[:, :1] for b in vx.split(512)]), vy).item()
            result[mode].append(value if np.isfinite(value) else str(value))
            if not np.isfinite(value):
                break
    return result


def evaluate(work, archive):
    from ensemble_selection_eval import duplicates, inputs, networks, predict, read

    studies = {}
    for seed in SEEDS:
        folder = work/f"label-{seed}"
        failure = folder/"failure.json"
        if failure.exists():
            studies[folder.name] = dict(seed=seed, failure=read(failure),
                                        completed={p.stem: read(p) for p in sorted(folder.glob("*-*.json"))})
        else:
            studies[folder.name] = read(folder/"selection.json")
    archive.mkdir(exist_ok=True, parents=True)
    write(archive/"search.json", dict(environment=manifest(), studies=studies))

    # All eight selections or recorded failures precede the first access to the test split.
    base.setup_worker()
    base.CACHE = work
    kernel = base.load_kernel()
    x, y, _ = inputs()
    scores = dict(overlap=duplicates(x), delta=y.tolist(), n=len(x[0]), models={})
    for name, study in studies.items():
        if "failure" in study:
            continue
        nets = networks(work/name, study)
        if len(nets) != 11:
            raise ValueError("expected one single network and ten ensemble members")
        result = predict(nets, x, y, kernel, None, None)
        chosen = [study["trials"][study["winner"]], *study["members"]]
        scores["models"][name] = dict(weights=[row["weights_sha256"] for row in chosen],
                                     **{k: np.asarray(v).tolist() for k, v in result.items()})
        print("evaluated", name, flush=True)
    write(archive/"scores.json", scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--evaluate", type=Path, metavar="ARCHIVE")
    mode.add_argument("--diagnose", type=Path, metavar="FILE",
                      help="replay the unstable 260124 member with the original histogram")
    mode.add_argument("--failure", type=Path, metavar="FILE", help="probe the 260126 failure")
    args = parser.parse_args()
    work = args.work.resolve()
    prepare(work, args.evaluate or args.diagnose or args.failure)
    if args.diagnose:
        from ensemble_selection_native import replay
        base.setup_worker()
        write(args.diagnose, replay(work, "label", 260124, 0, 34))
    elif args.failure:
        base.setup_worker()
        write(args.failure, replay_failure(work))
    elif args.evaluate:
        evaluate(work, args.evaluate)
    else:
        train(work, args.workers)
