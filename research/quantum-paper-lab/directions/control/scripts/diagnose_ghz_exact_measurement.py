"""Bounded GHZ recovery after replacing S4/S5 by the finite-step S3 instrument.

Reuse the failed final policy and archived S4/S5 continuations. Train only two
200-update Born-exact continuations, retaining the terminal single-shot reward.
All policies are evaluated in both environments on the same two preset seeds.
This local adaptation study does not replace the original paper reproduction.
"""
import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np

from diagnose_ghz_stagnation import replay_function, state_summary, write_json
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig


TRAIN_SEEDS = (20261104, 20261105)
EVAL_SEEDS = (200042, 300042)
UPDATES, COUNT = 200, 1000


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(a, b):
    delta = np.asarray(a, np.float64) - np.asarray(b, np.float64)
    return dict(mean=float(delta.mean()), se=float(delta.std(ddof=1) / np.sqrt(delta.size)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("prior", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    settings = json.loads((args.source / "settings.json").read_text())
    physical, algorithm = Config(**settings["physical"]), PPOConfig(**settings["ppo"])
    if physical.task != "ghz4" or physical.measurement_rule != "s4_s5":
        raise ValueError("Expected the archived GHZ4 S4/S5 policy")
    prior = json.loads((args.prior / "run.json").read_text())
    assert prior["status"] == "passed" and prior["ppo"] == settings["ppo"]
    assert Config(**prior["physical"]) == physical
    assert prior["continuation_updates"] == UPDATES
    assert prior["continuation_seeds"] == list(TRAIN_SEEDS)
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    paths = [args.source / n for n in ("settings.json", "checkpoint.msgpack", "evaluation.npz", "progress.jsonl")]
    paths += [args.prior / "run.json", args.prior / "continuation.json"]
    paths += [args.prior / f"single_shot-{s}" / "checkpoint.msgpack" for s in TRAIN_SEEDS]
    hashes = {str(path): digest(path) for path in paths}
    script_dir = Path(__file__).parent
    manifest = dict(status="running", paper_reproduced=False, command=sys.argv,
                    created_at=datetime.now(timezone.utc).isoformat(), source_sha256=hashes,
                    code_sha256={n: digest(script_dir / n) for n in
                                 (Path(__file__).name, "measurement_feedback.py", "measurement_ppo.py",
                                  "diagnose_ghz_stagnation.py")},
                    versions={n: importlib.metadata.version(n) for n in ("jax", "jaxlib", "flax", "optax", "numpy")},
                    physical=asdict(replace(physical, measurement_rule="born_exact")), ppo=asdict(algorithm),
                    continuation_seeds=list(TRAIN_SEEDS), continuation_updates=UPDATES,
                    new_training_episodes=len(TRAIN_SEEDS) * UPDATES * algorithm.envs,
                    new_training_steps=len(TRAIN_SEEDS) * UPDATES * algorithm.envs * physical.steps,
                    evaluation_seeds=list(EVAL_SEEDS), evaluation_episodes_per_seed=COUNT,
                    optimizer="Fresh Adam and step 0; original final weights; LR 5e-5 annealed over 20000 updates",
                    selection="Final checkpoint of each preset seed; all test trajectories; equal pooling of both test seeds",
                    reward="Original terminal single-shot S10 reward; no expected-energy reward",
                    scope="Local adaptation from one failed trained policy; no full retraining or paper-success claim",
                    source="CPL supplement S3 exact finite-strength instrument; legacy default remains S4/S5")
    write_json(args.output / "run.json", manifest)
    try:
        trainers = {rule: PPO(FeedbackModel(replace(physical, measurement_rule=rule)), algorithm)
                    for rule in ("s4_s5", "born_exact")}
        key, init_key = jax.random.split(jax.random.PRNGKey(settings["seed"]))
        initial = trainers["s4_s5"].initialize(init_key)
        template = dict(state=initial, key=key, completed=0, elapsed_seconds=0.)
        original = serialization.from_bytes(template, (args.source / "checkpoint.msgpack").read_bytes())
        assert original["completed"] == algorithm.updates
        params = original["state"].params
        policies = {"original": params, "zero_feedback": params}
        for seed in TRAIN_SEEDS:
            saved = serialization.from_bytes(dict(state=initial, key=key, completed=0),
                    (args.prior / f"single_shot-{seed}" / "checkpoint.msgpack").read_bytes())
            assert saved["completed"] == UPDATES
            policies[f"s4_s5-{seed}"] = saved["state"].params

        # Adding a new config option must not change the archived default stream.
        reproduced = jax.device_get(trainers["s4_s5"].evaluate(
            params, jax.random.PRNGKey(settings["seed"] + 100000), settings["eval_episodes"]))
        with np.load(args.source / "evaluation.npz", allow_pickle=False) as saved:
            for field, values in reproduced.items():
                np.testing.assert_array_equal(values, saved[field])
        manifest["legacy_evaluation_exactly_reproduced"] = True
        write_json(args.output / "run.json", manifest)

        replays = {(rule, seed): replay_function(t.model, seed, COUNT)
                   for rule, t in trainers.items() for seed in EVAL_SEEDS}
        evaluations, summaries = {}, {}

        def evaluate(label, weights):
            directory = args.output / label
            directory.mkdir(exist_ok=True)
            summaries[label], evaluations[label] = {}, {}
            for rule, trainer in trainers.items():
                data, per_seed = [], {}
                for seed in EVAL_SEEDS:
                    values = jax.device_get(trainer.evaluate(weights, jax.random.PRNGKey(seed), COUNT,
                                                           zero=label == "zero_feedback"))
                    psi, replay = jax.device_get(replays[rule, seed](jnp.asarray(values["control"])))
                    for field in ("energy", "fidelity", "reward"):
                        np.testing.assert_allclose(replay[field], values[field], rtol=1e-6,
                                                   atol=0 if field == "reward" else 5e-6)
                    np.savez_compressed(directory / f"{rule}-{seed}.npz", **values, terminal_state=psi)
                    item = state_summary(trainer.model, psi, replay)
                    # Primary F comes from the closed-loop evaluator, not replay fusion.
                    f = values["fidelity"][-1].astype(np.float64)
                    item.update(fidelity_mean=float(f.mean()), fidelity_sd=float(f.std(ddof=1)),
                                above_half_strict_count=int((f > .5).sum()),
                                above_half_count=int((f > .500001).sum()))
                    per_seed[str(seed)] = item
                    data.append((values, psi, replay))
                pooled = {k: np.concatenate([v[0][k] for v in data], axis=1) for k in data[0][0]}
                states = np.concatenate([v[1] for v in data])
                trajectories = {k: np.concatenate([v[2][k] for v in data], axis=1) for k in data[0][2]}
                item = state_summary(trainer.model, states, trajectories)
                f = pooled["fidelity"][-1].astype(np.float64)
                item.update(fidelity_mean=float(f.mean()), fidelity_sd=float(f.std(ddof=1)),
                            fidelity_se=float(f.std(ddof=1) / np.sqrt(len(f))),
                            energy_mean=float(pooled["energy"][-1].astype(np.float64).mean()),
                            episodes=len(f), above_half_strict_count=int((f > .5).sum()),
                            above_half_count=int((f > .500001).sum()),
                            fidelity_max=float(f.max()), fidelity_quantiles=np.quantile(f, [0, .1, .5, .9, 1]).tolist())
                summaries[label][rule] = dict(pooled=item, per_seed=per_seed)
                evaluations[label][rule] = f
            write_json(directory / "metrics.json", summaries[label])
            print(json.dumps(dict(evaluated=label, fidelity={r: v["pooled"]["fidelity_mean"]
                                                            for r, v in summaries[label].items()})), flush=True)

        for label, weights in policies.items():
            evaluate(label, weights)

        trainer = trainers["born_exact"]
        fresh = trainer.initialize(init_key).replace(params=params)
        assert int(fresh.step) == 0
        for seed in TRAIN_SEEDS:
            label = f"born_exact-{seed}"
            directory = args.output / label
            directory.mkdir()
            state, key, arm_start = fresh, jax.random.PRNGKey(seed), time.perf_counter()
            for update in range(1, UPDATES + 1):
                state, key, stats = trainer.update(state, key)
                stats = jax.device_get(stats)
                if not all(np.isfinite(np.asarray(v)).all() for v in stats.values()):
                    raise FloatingPointError("Non-finite continuation statistics")
                if update == 1 or update % 50 == 0:
                    record = {k: np.asarray(v).tolist() for k, v in stats.items()}
                    record.update(update=update, elapsed_seconds=time.perf_counter() - arm_start)
                    with (directory / "progress.jsonl").open("a") as f:
                        f.write(json.dumps(record) + "\n")
                    print(json.dumps(dict(arm=label, **record)), flush=True)
            (directory / "checkpoint.msgpack").write_bytes(serialization.to_bytes(
                dict(state=state, key=key, completed=UPDATES)))
            evaluate(label, state.params)

        comparisons = dict(
            original_environment_change=change(evaluations["original"]["born_exact"], evaluations["original"]["s4_s5"]),
            born_environment_change_from_original={label: change(v["born_exact"], evaluations["original"]["born_exact"])
                                                  for label, v in evaluations.items() if "-" in label},
            matched_training_seed_born_vs_legacy={str(seed): change(evaluations[f"born_exact-{seed}"]["born_exact"],
                                                                  evaluations[f"s4_s5-{seed}"]["born_exact"])
                                                 for seed in TRAIN_SEEDS})
        limits = ["Two continuation seeds share one failed full-training policy, not independent complete training runs.",
                  "200 updates test local adaptation; they cannot determine from-scratch 20000-update performance.",
                  "SE describes paired test trajectories, not training variability or uncertainty in the paper score.",
                  "S3 correction removes this finite-step sampling bias, not every unknown author setting.",
                  "Author GHZ dt/hyperparameters, ensemble32, action boundaries, initial input and selection remain unresolved."]
        write_json(args.output / "comparison.json", dict(policies=summaries, comparisons=comparisons, limits=limits))
        for path, original_digest in hashes.items():
            assert digest(Path(path)) == original_digest
        manifest.update(status="passed", exit_code=0, source_files_unchanged=True,
                        elapsed_seconds=time.perf_counter() - started)
        write_json(args.output / "run.json", manifest)
        print(json.dumps(dict(completed=True, comparisons=comparisons)), flush=True)
    except Exception as exc:
        manifest.update(status="failed", error=repr(exc), elapsed_seconds=time.perf_counter() - started)
        write_json(args.output / "run.json", manifest)
        raise


if __name__ == "__main__":
    main()
