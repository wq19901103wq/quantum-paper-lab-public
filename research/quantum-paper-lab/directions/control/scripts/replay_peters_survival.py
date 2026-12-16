"""Recover paired Fig. 4c cluster errors using the ten selected affine policies."""

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

LAB = Path(__file__).resolve().parents[1]
HOT = "hot_delta12p5"
SAC = LAB / "results/peters-sac-20261212"
CLOSED = LAB / "results/cavity-full-20261102"


def replay(job):
    source, policy, first, count = job
    sys.path.insert(0, str(source))
    import torch
    from scripts.evaluate_fig4 import run_episode
    from src.evaluation.benchmark_controllers import BenchmarkEnv
    from src.evaluation.fig4 import (
        DATA,
        SCENARIOS,
        WARMUP_BINS,
        FrozenActor,
        compact_record,
    )

    torch.set_num_threads(1)
    seeds = np.arange(first, first + count)
    rows = []
    for root, weights in (
        (CLOSED, DATA / "actors.npz"),
        (SAC, LAB / "references/peters/retrained.npz"),
    ):
        actor = FrozenActor(policy, weights)
        env = BenchmarkEnv(**SCENARIOS[HOT])
        try:
            episodes = [run_episode(env, actor, seed) for seed in seeds]
        finally:
            env.close()
        kept = np.array([ep[1] for ep in episodes])
        values = np.array([ep[2] for ep in episodes])
        record = compact_record(seeds, kept, values)
        with np.load(
            root / "evaluations" / (policy + ".npz"), allow_pickle=False
        ) as ref:
            for key, value in record.items():
                np.testing.assert_array_equal(
                    value, ref[key], err_msg=f"{policy}/{key}"
                )
        rows.append((kept, values[:, WARMUP_BINS : WARMUP_BINS + 100]))
        print(policy, root.name, "matched", count, flush=True)
    return rows


def summarize(pairs):
    # Retain the pairing across the ten policies before forming the score norm.
    ka, kb = [np.stack([p[j][0] for p in pairs]) for j in (0, 1)]
    common = ka & kb
    groups = []
    scores = []
    for j, mask in enumerate([ka, kb]):
        e = np.stack([p[j][1] for p in pairs])
        groups.append(e[common].mean(axis=0))
        score = np.where(mask[..., None], e - e[mask].mean(axis=0), 0.0)
        scores.append(score.sum(axis=0) / mask.sum())
    n = common.shape[1]
    se = (scores[1] - scores[0]).std(axis=0, ddof=1) * np.sqrt(n)
    return zip(range(100), se, *groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    src = args.source.resolve()
    sys.path.insert(0, str(src))
    from src.evaluation.fig4 import manifest

    info = manifest()
    names = [
        p["id"]
        for p in info["policies"]
        if p["scenario"] == HOT and p["family"] == "affine"
    ]
    if len(names) != 5 or (info["seed_start"], info["episodes"]) != (3000000, 1000):
        raise ValueError("unexpected Fig. 4c protocol")
    jobs = [(src, name, info["seed_start"], info["episodes"]) for name in names]
    with ProcessPoolExecutor(args.workers) as pool:
        pairs = list(pool.map(replay, jobs))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["index", "cluster_se", "author_common", "trained_common"])
        w.writerows(summarize(pairs))


if __name__ == "__main__":
    main()
