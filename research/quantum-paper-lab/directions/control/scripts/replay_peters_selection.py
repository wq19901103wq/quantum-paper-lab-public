"""Re-evaluate every winning Peters Fig. 4 controller with the authors' pinned code."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import partial
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def replay(name, root, source, work, training):
    sys.path.insert(0, str(source))
    import torch
    from scripts import export_actors, train_actors
    from scripts.evaluate_fig4 import evaluate_policy
    from src.evaluation.fig4 import FrozenActor, manifest, sha256
    from stable_baselines3.common.evaluation import evaluate_policy as validate
    from stable_baselines3.common.vec_env import DummyVecEnv

    torch.set_num_threads(1)
    archive = root / "results/peters-sac-20261212"
    saved = json.loads((archive / "metrics.json").read_text())["seeds"][name]
    policy, = (p for p in manifest()["policies"] if p["id"] == name)
    actor = root / "references/peters/retrained.npz"
    means = saved["validation_mean_rewards"]
    step = (means.index(max(means)) + 1) * 100_000
    if len(means) != 10 or step != saved["selected_step"]:
        raise ValueError(f"Selection mismatch for {name}")
    if training:
        folder = training / policy["scenario"] / name
        best = export_actors.completed(folder / "best_model.zip")
        export_actors.completed(folder / "final.zip")
        if sha256(best) != saved["best_sha256"]:
            raise ValueError(f"Checkpoint mismatch for {name}")
        with np.load(folder / "evaluations.npz") as history:
            np.testing.assert_array_equal(history["timesteps"], np.arange(1, 11)*100_000)
            np.testing.assert_array_equal(history["results"].mean(axis=1), means)
            rewards = history["results"][step//100_000-1]
            lengths = history["ep_lengths"][step//100_000-1]
        with np.load(actor) as packed:
            for key, array in export_actors.actor_weights(best).items():
                np.testing.assert_array_equal(packed[f"{name}/{key}"], array)

    class VectorActor(FrozenActor):
        def predict(self, observation, state=None, episode_start=None, deterministic=True):
            action, _ = super().predict(observation, deterministic=deterministic)
            return action.reshape(1, 1), None

    seed = train_actors.VALIDATION_SEED
    env = DummyVecEnv([partial(train_actors.make_env, seed, policy["scenario"])])
    try:
        env.seed(seed)
        score, duration = validate(VectorActor(name, actor), env, n_eval_episodes=100,
                                   deterministic=True, return_episode_rewards=True)
    finally:
        env.close()
    np.testing.assert_equal(np.mean(score), max(means))
    if training:
        np.testing.assert_array_equal(score, rewards)
        np.testing.assert_array_equal(duration, lengths)
    path = archive / "evaluations" / f"{name}.npz"
    if sha256(path) != saved["evaluation_sha256"]:
        raise ValueError(f"Test archive mismatch for {name}")
    evaluate_policy((policy, range(3_000_000, 3_001_000), work, actor))
    with np.load(path) as expected, np.load(work / path.name) as fresh:
        if set(expected.files) != set(fresh.files):
            raise ValueError(f"Test fields differ for {name}")
        for field in expected.files:
            np.testing.assert_array_equal(fresh[field], expected[field], err_msg=name+" "+field)
        retained = int(fresh["retained"].sum())
        count = len(fresh.files)
    print(name, step, retained, flush=True)
    return name, step, max(means), float(np.mean(score)), len(score), 1000, retained, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--training", type=Path, help="Optional full local training directory")
    parser.add_argument("--work", type=Path, required=True, help="New directory for test records")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    data = json.loads((ROOT / "results/peters-sac-20261212/metrics.json").read_text())
    names = sorted(data["seeds"])
    if len(names) != 30 or args.work.exists():
        raise ValueError("Expected 30 policies and an unused output directory")
    args.work.mkdir(parents=True)
    fn = partial(replay, root=ROOT, source=args.source.resolve(), work=args.work.resolve(),
                 training=args.training.resolve() if args.training else None)
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(fn, names))
    with (args.work / "selection.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("policy step best_mean replay_mean validation_episodes tests retained identical_fields".split())
        writer.writerows(rows)


if __name__ == "__main__":
    main()
