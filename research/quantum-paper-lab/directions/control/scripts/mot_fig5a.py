"""Fig. 5a continued-learning deployment for the MOT DDPG agent (Nat. Commun. 15, 8532 (2024)).

Deployment phase of Fig. 5a: after the initial 30k training episodes, exploration is
deactivated while learning continues, and the hidden detuning offset drifts at a fixed
rate (clipped at +/-5 Gamma). The per-episode random offset of the training phase is
kept and the drift is added on top ("an additional change of the environment"). The
replay memory of the initial phase is carried over so continued learning samples the
same recent-experience window (last 40k episodes) as regular training.

The initial phase reuses scripts/run_mot.py:
  .venv/bin/python -B scripts/run_mot.py --source <upstream> --output results/mot-fig5a-init-20261224 \
      --seed 42 --heatup-episodes 1000 --training-episodes 29000 --threads 1 [--resume]

Deployment runs one process per drift rate (7 rates), resumable:
  .venv/bin/python -B scripts/mot_fig5a.py deploy --source <upstream> \
      --init results/mot-fig5a-init-20261224/checkpoint.pt \
      --output results/mot-fig5a-r1.6-20261224 --rate 1.6 [--resume]

The published Fig. 5a curves (drift inputs and reward traces) were extracted from the
journal PDF into results/mot-fig5a-20261211/drift-and-paper-curves.csv.
"""
import argparse
import hashlib
import json
import platform
import resource
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mot import DDPG, GAMMA_MHZ, ImageGenerator, MOT, Replay
from mot_replay_storage import CompressedFrames
from run_mot import act, episode, write_json

RATES = (1.6, 0.82, 0.33, 0.0, -0.33, -0.82, -1.6)  # Gamma per 1e4 episodes, paper Fig. 5a legend
INITIAL_EPISODES = 30000
FINAL_EPISODE = 140000
CHECKPOINT_EVERY = 500


def drift_offset_mhz(rate, absolute_episode, initial_episodes=INITIAL_EPISODES):
    """Fig. 5a upper panel: linear ramp after the initial phase, clipped at +/-5 Gamma."""
    ramp = rate * max(absolute_episode - initial_episodes, 0) / 1.0e4
    return float(np.clip(ramp, -5.0, 5.0)) * GAMMA_MHZ


def carry_over_replay(src, dst, old_max, new_max):
    """Copy the initial replay and enlarge episode capacity from old_max to new_max.

    Frames move to zlib-compressed sqlite rows with the enlarged shape (raw 50x50x26
    uint8 frames for 140k episodes would need ~9 GB per rate); measurements/actions/
    rewards stay as enlarged npy memmaps. The source replay is left untouched.
    """
    shutil.copytree(src, dst)
    raw = np.load(dst / "frames.npy", mmap_mode="r")
    store = CompressedFrames(dst / "frames.sqlite", (new_max, *raw.shape[1:]))
    for ep in range(old_max):
        store[ep] = raw[ep]
        if ep % 2000 == 0:
            store.flush()
    store.flush()
    store.close()
    (dst / "frames.npy").unlink()
    for name in ("measurements", "actions", "rewards"):
        old = np.load(dst / (name + ".npy"))
        enlarged = np.lib.format.open_memmap(dst / (name + ".enlarged.npy"), mode="w+",
                                             dtype=old.dtype, shape=(new_max, *old.shape[1:]))
        enlarged[:old_max] = old
        enlarged.flush()
        del enlarged
        (dst / (name + ".npy")).unlink()
        (dst / (name + ".enlarged.npy")).rename(dst / (name + ".npy"))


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
    args_initial, args_final = INITIAL_EPISODES, FINAL_EPISODE
    if getattr(args, "initial_episodes", None):
        args_initial, args_final = args.initial_episodes, args.final_episode
    initial_episodes, final_episode = args_initial, args_final
    config = {"seed": args.seed, "rate_Gamma_per_1e4": args.rate,
              "initial_episodes": initial_episodes, "final_episode": final_episode,
              "exploration": False, "learning": True,
              "random_offset": {"add": "training-phase uniform(-5, 10) MHz continues; drift added on top",
                                "replace": "drift replaces the per-episode random offset"}[args.offset_mode],
              "offset_mode": args.offset_mode,
              "replay": "carried over from the initial phase (last-40k-episode sampling window)",
              "initial_checkpoint": str(args.init.resolve()),
              "source": str(args.source.resolve()), "author_commit": "f2ba16c5e97fbd3dad724815a82908116dfba8bf",
              "generator_sha256": hashlib.sha256(generator_file.read_bytes()).hexdigest(),
              "batch_size": 64, "gradient_updates_per_episode": 1,
              "python": platform.python_version(), "torch": torch.__version__}
    checkpoint = out / "checkpoint.pt"
    completed, elapsed = 0, 0
    if args.resume:
        state = torch.load(checkpoint, map_location="cpu", weights_only=False)
        if state["config"] != config:
            raise ValueError("resume configuration differs from saved configuration")
        learner.load_state_dict(state["learner"])
        rng.bit_generator.state = state["numpy_rng"]
        torch.set_rng_state(state["torch_rng"])
        env.rng.setstate(state["environment_rng"])
        completed, elapsed = state["completed"], state["elapsed_seconds"]
        # The jsonl can run ahead of the checkpoint (rows are appended every episode,
        # checkpoints every 500). Truncate to the checkpoint so resumed episodes are
        # not duplicated in the log.
        keep = completed - initial_episodes
        rows = (out / "deployment.jsonl").read_text().splitlines()[:keep]
        (out / "deployment.jsonl").write_text("\n".join(rows) + ("\n" if rows else ""))
    else:
        init = torch.load(args.init, map_location="cpu", weights_only=False)
        init_cfg = init["config"]
        if init_cfg["seed"] != args.seed or init_cfg["heatup_episodes"] + init_cfg["training_episodes"] != initial_episodes:
            raise ValueError("initial checkpoint does not match the requested initial-episode count")
        if checkpoint.exists() or (out / "deployment.jsonl").exists() or (out / "replay").exists():
            raise ValueError("existing run: use --resume or a new output directory")
        learner.load_state_dict(init["learner"])
        rng.bit_generator.state = init["numpy_rng"]
        torch.set_rng_state(init["torch_rng"])
        env.rng.setstate(init["environment_rng"])
        # Continued learning keeps the initial replay; new episodes append after it.
        if args.replay_template:
            shutil.copytree(args.replay_template, out / "replay")
        else:
            carry_over_replay(args.init.parent / "replay", out / "replay", initial_episodes, final_episode)
        completed = initial_episodes
    replay = Replay(out / "replay", final_episode, completed)
    total = final_episode
    run_record = {"status": "running", "paper_reproduced": False, "exit_code": None,
                  "command": [sys.executable, *sys.argv],
                  "scope": "Fig. 5a deployment phase: exploration off, learning on, detuning drift",
                  "config": config}
    write_json(out / "run.json", run_record)

    def save(status="running"):
        replay.flush()
        total_time = elapsed + time.perf_counter() - started
        state = {"config": config, "learner": learner.state_dict(), "completed": completed,
                 "elapsed_seconds": total_time, "numpy_rng": rng.bit_generator.state,
                 "torch_rng": torch.get_rng_state(), "environment_rng": env.rng.getstate()}
        temporary = out / "checkpoint.tmp.pt"
        torch.save(state, temporary)
        temporary.replace(checkpoint)
        write_json(out / "metrics.json", {"status": status, "paper_reproduced": False,
                   "completed_episodes": completed, "total_episodes": total,
                   "rate_Gamma_per_1e4": args.rate, "gradient_updates": learner.updates,
                   "elapsed_seconds": total_time,
                   "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
                   "config": config})
        write_json(out / "run.json", run_record | {"status": status, "exit_code": 0 if status == "passed" else None})

    with (out / "deployment.jsonl").open("a", buffering=1) as log:
        for i in range(completed, total):
            absolute = i + 1
            drift = drift_offset_mhz(args.rate, absolute, initial_episodes)
            episode_info = {}

            def choose(frames, measurement, step):
                if step == 0:
                    episode_info["random_offset_MHz"] = env.det_off
                    if args.offset_mode == "replace":
                        env.det_off = drift  # drift replaces the random draw
                    else:
                        env.det_off += drift  # per-episode drift, applied once after reset
                return act(learner.actor, frames, measurement)  # exploration deactivated

            def update(step):
                if step == 0:
                    learner.update(replay.sample(rng))  # learning continues

            frames, measurements, actions, rewards = episode(env, choose, 1, on_step=update)
            replay.add(frames, measurements, actions, rewards)
            row = {"episode": absolute, "rate": args.rate, "drift_MHz": drift,
                   "random_offset_MHz": episode_info["random_offset_MHz"],
                   "total_offset_MHz": env.det_off,
                   "reward": env.reward, "N": env.Natoms, "T": env.Temp,
                   "updates": learner.updates,
                   "elapsed_seconds": elapsed + time.perf_counter() - started}
            log.write(json.dumps(row) + "\n")
            completed += 1
            if completed % CHECKPOINT_EVERY == 0 or completed == total:
                save()
                print(json.dumps({"completed": completed, "episode": absolute,
                                  "reward": env.reward, "drift_MHz": drift}), flush=True)
    save("passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("deploy",))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--init", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rate", type=float, required=True, choices=RATES)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--initial-episodes", type=int, default=INITIAL_EPISODES,
                        help="smoke tests only; the paper value is 30000")
    parser.add_argument("--final-episode", type=int, default=FINAL_EPISODE,
                        help="smoke tests only; the paper value is 140000")
    parser.add_argument("--replay-template", type=Path, default=None,
                        help="pre-built enlarged replay directory (skips per-rate frame compression)")
    parser.add_argument("--offset-mode", choices=("add", "replace"), default="add",
                        help="add: drift on top of the random offset (default); replace: drift only")
    args = parser.parse_args()
    run(args)
