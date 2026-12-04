#!/usr/bin/env python3
"""Run/resume the published MOT DDPG budget; retain every evaluation trajectory."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import platform
import resource
import sys
import time

import numpy as np
from scipy.interpolate import CubicSpline
import torch

from mot import DDPG, ImageGenerator, MOT, Replay


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def act(actor, frames, measurements):
    with torch.inference_mode():
        return float(actor(torch.from_numpy(np.stack(frames)[None]),
                           torch.from_numpy(measurements[None]))[0, 0])


def episode(env, choose, index=1, on_step=None):
    frame, measure = env.reset(index)
    stack = deque([frame] * 4, maxlen=4)
    frames, measurements, actions, rewards = [frame], [measure], [], []
    for step in range(25):
        action = choose(stack, measure, step)
        (frame, measure), reward, done = env.step(action)
        stack.append(frame)
        frames.append(frame)
        measurements.append(measure)
        actions.append(action)
        rewards.append(reward)
        if on_step is not None:
            on_step(step)
    return frames, measurements, actions, rewards


def evaluation(env, learner, data_dir, generator, episode_id):
    # Author policy tests consume the same environment RNG as training. The
    # added fixed reference gets a copy, so it cannot change policy training.
    baseline = MOT(data_dir, generator)
    # The LUT is not assumed unimodal: evaluate every cubic stationary point.
    order = np.argsort(env.det_L)
    curve = CubicSpline(env.det_L[order], env.L_exp[order])
    candidates = np.r_[min(env.det_L), curve.derivative().roots(extrapolate=False), max(env.det_L)]
    optimum = float(candidates[np.argmax(env.L_intrp(candidates))])
    records = []
    for shot in range(1, 11):
        baseline.rng.setstate(env.rng.getstate())
        episode(env, lambda frames, m, s: act(learner.actor, frames, m), shot)
        policy_trace, policy_reward = env.history, env.reward
        # Baseline ignores the hidden offset; it shares the initial RNG state,
        # but later noise draws can diverge when one policy crosses resonance.
        episode(baseline, lambda f, m, s: 1. if s == 24 else -optimum / 50, shot)
        records.append({"shot": shot, "offset_step_at_15": shot > 5,
                        "policy_reward": policy_reward, "reference_reward": baseline.reward,
                        "policy_trace": policy_trace, "reference_trace": baseline.history})
    return {"training_episode": episode_id, "reference_loading_detuning": optimum,
            "policy_mean_reward": float(np.mean([r["policy_reward"] for r in records])),
            "reference_mean_reward": float(np.mean([r["reference_reward"] for r in records])),
            "trace_columns": ["step", "raw_action", "set_detuning", "hidden_offset", "actual_detuning", "N", "T", "reward"],
            "records": records}


def run(args):
    started = time.perf_counter()
    out, data = args.output.resolve(), args.source.resolve() / "exp_MOT_dataset/FluoImgs7_results"
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    torch.manual_seed(args.seed)
    generator_file = data / "MOT_fluo_img_generator.h5"
    generator = ImageGenerator(generator_file)
    env = MOT(data, generator, args.seed)
    learner = DDPG()
    rng = np.random.default_rng(args.seed)
    checkpoint = out / "checkpoint.pt"
    config = {"seed": args.seed, "heatup_episodes": args.heatup_episodes,
              "training_episodes": args.training_episodes, "threads": args.threads,
              "source": str(args.source.resolve()), "author_commit": "f2ba16c5e97fbd3dad724815a82908116dfba8bf",
              "generator_sha256": hashlib.sha256(generator_file.read_bytes()).hexdigest(),
              "batch_size": 64, "replay_transition_capacity": 1000000,
              "eval_every_training_episodes": 200, "eval_shots": 10,
              "gradient_updates_per_training_episode": 1,
              "gradient_update_after_step": 1, "python": platform.python_version(), "torch": torch.__version__}
    completed, elapsed, last_eval = 0, 0., None
    if args.resume:
        state = torch.load(checkpoint, map_location="cpu", weights_only=False)
        if state["config"] != config:
            raise ValueError("resume configuration differs from saved configuration")
        learner.load_state_dict(state["learner"])
        rng.bit_generator.state = state["numpy_rng"]
        torch.set_rng_state(state["torch_rng"])
        env.rng.setstate(state["environment_rng"])
        completed, elapsed, last_eval = state["completed"], state["elapsed_seconds"], state["last_evaluation"]
    elif checkpoint.exists() or (out / "training.jsonl").exists():
        raise ValueError("existing run: use --resume or a new output directory")
    replay = Replay(out / "replay", args.heatup_episodes + args.training_episodes, completed)
    scope = "Author release MOT simulation, PyTorch compatibility port; final policy, not best checkpoint."
    run_record = {"status": "running", "paper_reproduced": False, "exit_code": None,
                  "command": [sys.executable, *sys.argv], "scope": scope, "config": config}
    write_json(out / "run.json", run_record)

    def save(status="running"):
        replay.flush()
        total_time = elapsed + time.perf_counter() - started
        state = {"config": config, "learner": learner.state_dict(), "completed": replay.completed,
                 "elapsed_seconds": total_time, "numpy_rng": rng.bit_generator.state,
                 "torch_rng": torch.get_rng_state(), "environment_rng": env.rng.getstate(),
                 "last_evaluation": last_eval}
        temporary = out / "checkpoint.tmp.pt"
        torch.save(state, temporary)
        temporary.replace(checkpoint)
        metrics = {"status": status, "paper_reproduced": False, "completed_episodes": replay.completed,
                   "heatup_completed": min(replay.completed, args.heatup_episodes),
                   "training_completed": max(0, replay.completed - args.heatup_episodes),
                   "gradient_updates": learner.updates, "elapsed_seconds": total_time,
                   "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
                   "last_evaluation": last_eval, "config": config}
        write_json(out / "metrics.json", metrics)
        write_json(out / "run.json", run_record | {"status": status, "exit_code": 0 if status == "passed" else None})

    total = args.heatup_episodes + args.training_episodes
    (out / "evaluations").mkdir(exist_ok=True)
    # A resumed log may have a tail newer than the checkpoint. Keep it intact;
    # `completed_episode` is the stable key and the latest record wins.
    with (out / "training.jsonl").open("a", buffering=1) as log:
        for ep in range(completed, total):
            warmup = ep < args.heatup_episodes
            ou = 0.
            losses = None

            def choose(frames, measurement, step):
                nonlocal ou
                if warmup:
                    return float(rng.uniform(0, 1))
                ou += -.15 * ou * .01 + .1 * rng.normal() * np.sqrt(.01)
                return act(learner.actor, frames, measurement) + ou

            def update(step):
                nonlocal losses
                if not warmup and step == 0:
                    losses = learner.update(replay.sample(rng))

            frames, measurements, actions, rewards = episode(env, choose, on_step=update)
            replay.add(frames, measurements, actions, rewards)
            row = {"completed_episode": ep + 1, "phase": "heatup" if warmup else "train",
                   "reward": env.reward, "N": env.Natoms, "T": env.Temp,
                   "offset": env.det_off, "action_min": min(actions), "action_max": max(actions),
                   "updates": learner.updates, "losses": losses,
                   "elapsed_seconds": elapsed + time.perf_counter() - started}
            log.write(json.dumps(row) + "\n")
            training_episode = ep + 1 - args.heatup_episodes
            if not warmup and (training_episode % 200 == 0 or ep + 1 == total):
                last_eval = evaluation(env, learner, data, generator, training_episode)
                write_json(out / "evaluations" / f"episode-{training_episode:06d}.json", last_eval)
            if (ep + 1) % 200 == 0 or ep + 1 == total:
                save()
                print(json.dumps(row | {"last_eval_policy_reward": None if last_eval is None else last_eval["policy_mean_reward"]}), flush=True)
    save("passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--heatup-episodes", type=int, default=1000)
    parser.add_argument("--training-episodes", type=int, default=60000)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--resume", action="store_true")
    run(parser.parse_args())
