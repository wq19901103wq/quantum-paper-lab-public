"""Run Peters Fig. 4 with the published SAC trainer and evaluate each seed's best actor.

Use the interpreter with the author's requirements.txt. Provide the unmodified author
checkout as --source. Outputs, including all SB3 checkpoints, stay under --output.
"""
import argparse
import fcntl
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor


def train_and_test(args, policy):
    import numpy as np
    from scripts import export_actors, train_actors
    from scripts.evaluate_fig4 import evaluate_policy
    from src.evaluation.fig4 import validate_record

    folder = args.output / "training" / policy["scenario"] / policy["id"]
    folder.mkdir(parents=True, exist_ok=True)
    best = folder / "best_model.zip"
    with (folder / "worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        config = folder / "config.json"
        recorded = json.loads(config.read_text()) if config.exists() else {}
        if "total_timesteps" not in recorded:
            # The published trainer restarts from step zero. Preserve incomplete attempts.
            if config.exists():
                archived = folder / f"interrupted-{time.time_ns()}"
                archived.mkdir()
                for name in ("config.json", "best_model.zip", "final.zip", "evaluations.npz", "progress.jsonl"):
                    if (folder / name).exists():
                        (folder / name).rename(archived / name)
            train_actors.run_directory = lambda *_: folder
            class Progress(train_actors.FixedValidation):
                def _on_rollout_end(self):
                    super()._on_rollout_end()
                    if self.num_timesteps == 2048 or self.num_timesteps % 10240 == 0:
                        with (folder / "progress.jsonl").open("a") as stream:
                            print(json.dumps({"unix_time": time.time(), "steps": self.num_timesteps,
                                              "completed_updates": self.model._n_updates}), file=stream)
            train_actors.FixedValidation = Progress
            sys.argv = ["train_actors.py", "--actor", policy["family"], "--scenario", policy["scenario"],
                        "--seed", str(policy["training_seed"])]
            train_actors.main()
        recorded = json.loads(config.read_text())
        updates = 506880 if policy["family"] == "mlp_large" else 126720
        if (recorded["actor"], recorded["scenario"], recorded["seed"], recorded["steps"],
            recorded["total_timesteps"], recorded["gradient_updates"]) != (
            policy["family"], policy["scenario"], policy["training_seed"], 1020000, policy["training_steps"], updates):
            raise ValueError(f"Unexpected training budget or run identity: {folder}")
        export_actors.completed(folder / "final.zip")
        export_actors.completed(best)
        with np.load(folder / "evaluations.npz", allow_pickle=False) as history:
            np.testing.assert_array_equal(history["timesteps"], np.arange(100000, 1000001, 100000))
            assert history["results"].shape == (10, 100)
            rewards = history["results"].mean(axis=1)
            assert np.isfinite(rewards).all()
            selected = int(history["timesteps"][np.argmax(rewards)])
        actor = folder / "actor.npz"
        export_actors.pack(actor, {policy["id"]: best})
        # An interrupted test writes only here; publish the finished file in one rename.
        tests = args.output / "evaluations"
        tests.mkdir(exist_ok=True)
        test = tests / (policy["id"] + ".npz")
        seeds = range(3000000, 3001000)
        summary = folder / "result.json"
        if not (summary.exists() and test.exists() and
                json.loads(summary.read_text())["best_sha256"] == recorded["checkpoints_sha256"][best.name]):
            print(evaluate_policy((policy, seeds, folder, actor)), flush=True)
            (folder / test.name).replace(test)
        with np.load(test, allow_pickle=False) as record:
            validate_record(record, np.asarray(seeds))
            assert record["noise_model"].item() == recorded["noise_model"]
            survived = int(record["retained"].sum())
            energy = float(record["energy20"][record["retained"]].mean())
        result = dict(policy=policy["id"], selected_step=selected, mean_validation_reward=float(max(rewards)),
                      best_sha256=recorded["checkpoints_sha256"][best.name], test_episodes=len(seeds),
                      survived=survived, survivor_energy_546us_uK=energy)
        pending = summary.with_suffix(".tmp")
        pending.write_text(json.dumps(result, indent=2) + "\n")
        pending.replace(summary)
        print(result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--policy", help="Run one manifest policy in this process")
    args = parser.parse_args()
    args.source, args.output = args.source.resolve(), args.output.resolve()
    sys.path.insert(0, str(args.source))
    from src.evaluation.fig4 import LEARNED, manifest
    policies = [p for p in manifest()["policies"] if p["family"] in LEARNED]
    if args.policy:
        train_and_test(args, next(p for p in policies if p["id"] == args.policy))
        # Publish each completed seed while the remainder of a multi-hour batch trains.
        subprocess.run([sys.executable, str(Path(__file__).with_name("peters_sac_compare.py")), "--partial",
                        "--source", str(args.source), "--output", str(args.output)], check=True)
        return
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "batch.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        protocol = Path(__file__).resolve().parents[1] / "results/peters-sac-20261212/protocol.json"
        if not (args.output / "protocol.json").exists():
            shutil.copyfile(protocol, args.output / "protocol.json")
        def run(policy):
            folder = args.output / "logs"
            folder.mkdir(exist_ok=True)
            print(time.strftime("%F %T"), "start", policy["id"], flush=True)
            with (folder / (policy["id"] + ".log")).open("a") as log:
                subprocess.run([sys.executable, "-u", __file__, "--source", str(args.source), "--output",
                                str(args.output), "--policy", policy["id"]], stdout=log, stderr=subprocess.STDOUT,
                               check=True)
            print(time.strftime("%F %T"), "finished", policy["id"], flush=True)
        # Finish the deployed small network at both operating points first.
        policies.sort(key=lambda p: (LEARNED.index(p["family"]), p["scenario"] != "nominal", p["training_seed"]))
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(run, p) for p in policies]
            try:
                for future in futures:
                    future.result()
            except BaseException:
                for future in futures:
                    future.cancel()
                raise
        subprocess.run([sys.executable, str(Path(__file__).with_name("peters_sac_compare.py")),
                        "--source", str(args.source), "--output", str(args.output)], check=True)


if __name__ == "__main__":
    main()
