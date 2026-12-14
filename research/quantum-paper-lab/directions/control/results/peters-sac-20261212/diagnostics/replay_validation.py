"""Replay both seed-22 actors through the validation environment used to select checkpoints."""
import argparse
from functools import partial
import json
from pathlib import Path
import sys

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from scripts.train_actors import VALIDATION_SEED, make_env
    from src.evaluation.fig4 import DATA, FrozenActor, sha256
    from stable_baselines3.common.evaluation import evaluate_policy
    from stable_baselines3.common.vec_env import DummyVecEnv
    import torch

    class VectorActor(FrozenActor):
        def predict(self, observation, state=None, episode_start=None, deterministic=True):
            action, _ = super().predict(observation, deterministic=deterministic)
            return action.reshape(1, 1), None

    torch.set_num_threads(1)
    out = Path(__file__).resolve().parent
    name = "mlp_22_nominal"
    folder = out.parent / "training" / "nominal" / name
    with np.load(folder / "evaluations.npz", allow_pickle=False) as history:
        best = int(np.argmax(history["results"].mean(axis=1)))
        step = int(history["timesteps"][best])
        expected_rewards, expected_lengths = history["results"][best], history["ep_lengths"][best]

    result = {"policy": name, "validation_seed": VALIDATION_SEED, "episodes": 100,
              "retrained_selected_step": step, "actors": {}}
    for label, path in (("retrained", folder / "actor.npz"), ("author", DATA / "actors.npz")):
        env = DummyVecEnv([partial(make_env, VALIDATION_SEED, "nominal")])
        try:
            env.seed(VALIDATION_SEED)
            rewards, lengths = evaluate_policy(VectorActor(name, path), env, n_eval_episodes=100,
                                                deterministic=True, return_episode_rewards=True)
        finally:
            env.close()
        if label == "retrained":
            np.testing.assert_array_equal(rewards, expected_rewards)
            np.testing.assert_array_equal(lengths, expected_lengths)
        result["actors"][label] = {"file_sha256": sha256(path), "mean_reward": float(np.mean(rewards)),
                                   "rewards": rewards, "lengths": lengths}
    result["mean_reward_difference"] = (result["actors"]["retrained"]["mean_reward"]
                                        - result["actors"]["author"]["mean_reward"])
    (out / "validation-mlp-22.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(step, {label: item["mean_reward"] for label, item in result["actors"].items()})


if __name__ == "__main__":
    main()
