"""Train finite-step measurement-feedback PPO, with exact update-boundary resume."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import resource
import sys
import time

from flax import serialization
import jax
import numpy as np

from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPOConfig, PPO


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--task", choices=["ghz4", "ghz22", "bhm"], default="ghz4")
    p.add_argument("--interaction", type=float, default=3.)
    p.add_argument("--periodic", action="store_true")
    p.add_argument("--dt", type=float, default=.2)
    p.add_argument("--gamma-time", type=float, default=1.2)
    p.add_argument("--envs", type=int, default=512)
    p.add_argument("--updates", type=int, default=20000)
    p.add_argument("--stop-after", type=int)
    p.add_argument("--checkpoint-every", type=int, default=100)
    p.add_argument("--log-every", type=int, help="Record statistics more often than checkpoints")
    p.add_argument("--action-rule", choices=["mean_clip", "squashed"], default="mean_clip")
    p.add_argument("--feedback-std-floor", type=float, default=0.)
    p.add_argument("--measurement-rule", choices=["s4_s5", "born_exact"], default="s4_s5")
    p.add_argument("--eval-episodes", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    physical = Config(task=args.task, interaction=args.interaction, periodic=args.periodic,
                      dt=args.dt, gamma_time=args.gamma_time, measurement_rule=args.measurement_rule)
    algorithm = PPOConfig(envs=args.envs, updates=args.updates, action_rule=args.action_rule,
                          feedback_std_floor=args.feedback_std_floor)
    log_every = args.log_every if args.log_every is not None else args.checkpoint_every
    if log_every < 1 or args.checkpoint_every < 1:
        p.error("Logging and checkpoint intervals must be positive")
    settings = dict(physical=asdict(physical), ppo=asdict(algorithm), seed=args.seed,
                    eval_episodes=args.eval_episodes)
    output = args.output
    if output.exists() and not args.resume:
        raise FileExistsError("Use a new output directory or --resume")
    output.mkdir(parents=True, exist_ok=True)
    model = FeedbackModel(physical)
    trainer = PPO(model, algorithm)
    key, init_key = jax.random.split(jax.random.PRNGKey(args.seed))
    state = trainer.initialize(init_key)
    completed, previous_seconds = 0, 0.
    template = {"state": state, "key": key, "completed": 0, "elapsed_seconds": 0.}
    if args.resume:
        previous_settings = json.loads((output / "settings.json").read_text())
        # Archives made before measurement_rule existed used S4/S5. Normalize
        # only in memory; do not rewrite their original settings or results.
        previous_settings["physical"] = asdict(Config(**previous_settings["physical"]))
        previous_settings["ppo"] = asdict(PPOConfig(**previous_settings["ppo"]))
        if previous_settings != settings:
            raise ValueError("Resume settings differ, including total annealing budget")
        restored = serialization.from_bytes(template, (output / "checkpoint.msgpack").read_bytes())
        state, key, completed, previous_seconds = (restored[k] for k in ("state", "key", "completed", "elapsed_seconds"))
    else:
        (output / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    start = time.perf_counter()
    def elapsed():
        return previous_seconds + time.perf_counter() - start
    run = dict(status="running", paper_reproduced=False, command=sys.argv,
               started_at=datetime.now(timezone.utc).isoformat(), scope="single-policy finite-step simulation",
               versions={n: importlib.metadata.version(n) for n in ("jax", "jaxlib", "flax", "optax", "numpy")},
               source="PureJaxRL 31756b197773a52db763fdbe6d635e4b46522a73 + CPL supplement 2026-10-16",
               selection="final checkpoint; no best-trajectory selection", settings=settings)
    def write_run():
        run.update(completed_updates=int(completed), elapsed_seconds=elapsed())
        (output / "run.json").write_text(json.dumps(run, indent=2) + "\n")
    def checkpoint():
        data = dict(state=state, key=key, completed=int(completed), elapsed_seconds=elapsed())
        temp = output / "checkpoint.msgpack.tmp"
        temp.write_bytes(serialization.to_bytes(data))
        temp.replace(output / "checkpoint.msgpack")
        write_run()
    write_run()
    # Evaluations use independent keys and never consume training randomness.
    eval_key = jax.random.PRNGKey(args.seed + 100000)
    if not args.resume:
        for name, zero in [("initial", False), ("zero_feedback", True)]:
            evaluation = jax.device_get(trainer.evaluate(state.params, eval_key, args.eval_episodes, zero))
            np.savez_compressed(output / f"{name}.npz", **evaluation)
        checkpoint()
    stop = min(args.updates, args.stop_after if args.stop_after is not None else args.updates)
    while completed < stop:
        state, key, stats = trainer.update(state, key)
        # Wait here so elapsed time includes every update and failures surface.
        stats = jax.device_get(stats)
        completed += 1
        if not all(np.isfinite(np.asarray(v)).all() for v in stats.values()):
            raise FloatingPointError("Non-finite training statistics; last good checkpoint retained")
        save = completed == 1 or completed % args.checkpoint_every == 0 or completed == stop
        if save or completed % log_every == 0:
            record = {k: np.asarray(v).tolist() for k, v in stats.items()}
            record.update(update=int(completed), elapsed_seconds=elapsed())
            with (output / "progress.jsonl").open("a") as stream:
                stream.write(json.dumps(record) + "\n")
        if save:
            print(json.dumps(record), flush=True)
            checkpoint()
    evaluation = jax.device_get(trainer.evaluate(state.params, eval_key, args.eval_episodes))
    np.savez_compressed(output / "evaluation.npz", **evaluation)
    metrics = dict(paper_reproduced=False, completed_updates=int(completed), budget_updates=args.updates,
                   episodes=int(completed * args.envs), ground_energy=float(model.arrays["ground_energy"]),
                   elapsed_seconds=elapsed(), peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   comparisons={}, limitations=["single policy, ensemble size32 meaning unresolved",
                     "initial measurement weights and GHZ dt unspecified", "author fixed-feedback baseline absent",
                     "action clipping versus mean squashing unresolved"])
    for name, filename in [("final", "evaluation"), ("initial_policy", "initial"), ("zero_feedback_local", "zero_feedback")]:
        with np.load(output / f"{filename}.npz") as data:
            metrics["comparisons"][name] = dict(episodes=data["energy"].shape[1],
                final_energy_mean=float(data["energy"][-1].mean()), final_energy_sd=float(data["energy"][-1].std(ddof=1)),
                final_fidelity_mean=float(data["fidelity"][-1].mean()), final_fidelity_sd=float(data["fidelity"][-1].std(ddof=1)))
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    run.update(status="passed" if completed == args.updates else "partial", exit_code=0)
    write_run()
    print(json.dumps(metrics), flush=True)


if __name__ == "__main__":
    main()
