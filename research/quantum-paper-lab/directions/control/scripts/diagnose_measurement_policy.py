"""Paired sampled/mean-action evaluation of an existing final checkpoint.

This does not train, select a model, or replace the run's primary evaluation.
Both modes reuse the original initial-state and Wiener random numbers. The
mean-action mode is a local sensitivity check, not a confirmed author setting.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np

from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig


def summarize(evaluation, mask):
    energy = evaluation["energy"][-1, mask].astype(np.float64)
    fidelity = evaluation["fidelity"][-1, mask].astype(np.float64)
    return dict(episodes=len(fidelity), energy_mean=float(energy.mean()),
                fidelity_mean=float(fidelity.mean()), fidelity_sd=float(fidelity.std(ddof=1)),
                fidelity_median=float(np.median(fidelity)),
                below_50_count=int((fidelity < .5).sum()),
                above_99_count=int((fidelity > .99).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    directory = args.run_dir
    settings = json.loads((directory / "settings.json").read_text())
    run = json.loads((directory / "run.json").read_text())
    if run["status"] != "passed" or run["completed_updates"] != settings["ppo"]["updates"]:
        raise ValueError("This diagnostic requires a completed final checkpoint")
    model = FeedbackModel(Config(**settings["physical"]))
    trainer = PPO(model, PPOConfig(**settings["ppo"]))
    key, init_key = jax.random.split(jax.random.PRNGKey(settings["seed"]))
    template = dict(state=trainer.initialize(init_key), key=key, completed=0, elapsed_seconds=0.)
    checkpoint = (directory / "checkpoint.msgpack").read_bytes()
    restored = serialization.from_bytes(template, checkpoint)
    if restored["completed"] != run["completed_updates"]:
        raise ValueError("Checkpoint and run update counts differ")
    count = settings["eval_episodes"]
    eval_seed = settings["seed"] + 100000
    eval_key = jax.random.PRNGKey(eval_seed)
    with np.load(directory / "evaluation.npz", allow_pickle=False) as saved:
        original = dict(saved)
    sampled = jax.device_get(trainer.evaluate(restored["state"].params, eval_key, count))
    difference = {k: float(np.max(abs(sampled[k] - original[k]))) for k in original}
    for name in original:
        np.testing.assert_allclose(sampled[name], original[name], rtol=1e-6, atol=2e-6)
    mean_action = jax.device_get(trainer.evaluate(
        restored["state"].params, eval_key, count, deterministic=True))

    # Recover initial groups with exactly the original reset split order.
    _, reset_key = jax.random.split(eval_key)
    init_state_key, _ = jax.random.split(reset_key)
    initial_index = np.asarray(jax.random.categorical(
        init_state_key, jnp.log(model.arrays["initial_probs"]), shape=(count,)))
    masks = {"all": np.ones(count, dtype=bool)}
    if model.config.task == "bhm":
        masks.update(no_defect=initial_index == 0, particle_hole=initial_index != 0)
    summaries = {}
    for group, mask in masks.items():
        delta = (mean_action["fidelity"][-1, mask].astype(np.float64)
                 - sampled["fidelity"][-1, mask].astype(np.float64))
        summaries[group] = dict(
            sampled=summarize(sampled, mask), mean_action=summarize(mean_action, mask),
            paired_fidelity_change_mean=float(delta.mean()),
            paired_fidelity_change_se=float(delta.std(ddof=1) / np.sqrt(len(delta))))

    output = directory / "evaluation-sensitivity"
    output.mkdir(exist_ok=True)
    np.savez_compressed(output / "mean-action.npz", **mean_action, initial_index=initial_index)
    sources = {name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
               for name in ("settings.json", "checkpoint.msgpack", "evaluation.npz")}
    result = dict(created_at=datetime.now(timezone.utc).isoformat(), command=sys.argv,
                  task=model.config.task, completed_updates=int(restored["completed"]),
                  evaluation_seed=eval_seed, episodes=count, source_sha256=sources,
                  sampled_replay_max_abs_difference=difference, groups=summaries,
                  interpretation="Frozen final checkpoint; paired local evaluation sensitivity, not an author setting.",
                  limitations=["The author evaluation action rule is not specified.",
                               "Both modes share initial states and Gaussian draws, but observations change with actions.",
                               "The paired standard error excludes training-seed variability.",
                               "Primary evaluation and checkpoint are unchanged; no selection or new training."])
    (output / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
