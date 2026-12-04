"""Bounded GHZ4 stagnation study; never replaces the paper reproduction.

Replay archived controls, decompose terminal reward variance, and optionally
compare short continuations with single-shot versus conditional-mean rewards.
The latter uses simulator state for a diagnostic reward, not an experimental
method. Both continuations reset Adam and its schedule, retaining final weights.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np

from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig


class ExpectedRewardModel(FeedbackModel):
    def terminal_reward(self, psi, key):
        energy, _ = self.score(psi)
        return self.arrays["ground_energy"] - energy


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def reward_moments(model, psi):
    """Exact conditional moments of S10, summing groups and Born outcomes."""
    a = {k: np.asarray(v) for k, v in model.arrays.items()}
    psi = np.asarray(psi, dtype=np.complex128)
    psi = psi / np.linalg.norm(psi, axis=-1, keepdims=True)
    groups = len(a["group_values"])
    probs = abs(np.einsum("gji,bj->bgi", a["group_vectors"].conj(), psi))**2 / groups
    rewards = -groups * (a["group_values"] - a["group_centers"][:, None])
    mean = (probs * rewards).sum((1, 2))
    variance = (probs * rewards**2).sum((1, 2)) - mean**2
    energy = np.einsum("bi,ij,bj->b", psi.conj(), a["objective"], psi).real
    np.testing.assert_allclose(mean, float(a["ground_energy"]) - energy, atol=2e-6)
    conditional = float(variance.mean())
    between = float(mean.var())
    return dict(expected_reward_mean=float(mean.mean()),
                mean_conditional_variance=conditional,
                between_trajectory_expected_reward_variance=between,
                terminal_measurement_fraction_of_total_variance=conditional / (conditional + between)
                if conditional + between > 1e-12 else 0.,
                batch512_reward_mean_sd=float(np.sqrt((conditional + between) / 512)),
                distribution={str(float(r)): float(probs[:, rewards == r].sum(1).mean())
                              for r in np.unique(rewards)})


def replay_function(model, seed, count):
    @jax.jit
    def replay(actions):
        key, reset_key = jax.random.split(jax.random.PRNGKey(seed))
        psi, _ = model.reset(reset_key, count)

        def advance(carry, item):
            psi, key = carry
            t, action = item
            key, _, dynamics_key = jax.random.split(key, 3)
            before_measure = model.unitary(psi, action[:, :4])
            psi, _, reward, energy, fidelity = model.step(
                psi, action, dynamics_key, t == model.config.steps - 1)
            return (psi, key), dict(energy=energy, fidelity=fidelity, reward=reward,
                                   p0_before_measure=abs(before_measure[:, 0])**2,
                                   p0_after_measure=abs(psi[:, 0])**2)

        (psi, _), trajectory = jax.lax.scan(
            advance, (psi, key), (jnp.arange(model.config.steps), actions))
        return psi, trajectory
    return replay


def state_summary(model, psi, trajectory):
    psi = np.asarray(psi, np.complex128)
    fidelity = trajectory["fidelity"][-1].astype(np.float64)
    return dict(fidelity_mean=float(fidelity.mean()), fidelity_sd=float(fidelity.std(ddof=1)),
                above_half_count=int((fidelity > .5 + 1e-6).sum()),
                energy_mean=float(trajectory["energy"][-1].mean()),
                p0000_mean=float((abs(psi[:, 0])**2).mean()),
                p1111_mean=float((abs(psi[:, -1])**2).mean()),
                coherence_abs_mean=float(abs(psi[:, 0] * psi[:, -1].conj()).mean()),
                p0_before_measure_by_step=trajectory["p0_before_measure"].mean(1).tolist(),
                p0_after_measure_by_step=trajectory["p0_after_measure"].mean(1).tolist(),
                reward=reward_moments(model, psi))


def policy_outputs(trainer, params, seed, count):
    @jax.jit
    def collect(params):
        _, trajectory = trainer.rollout(params, jax.random.PRNGKey(seed), count)
        _, mean, log_std, _ = trainer.network.apply(
            params, jnp.zeros((count, 128)), trajectory["obs"])
        return mean, jnp.exp(log_std)
    mean, std = jax.device_get(collect(params))
    return dict(mean_abs_by_channel=abs(mean).mean((0, 1)).tolist(),
                std_mean_by_channel=std.mean((0, 1)).tolist(),
                mean_near_bound_fraction_by_channel=(abs(mean) >= 4.9).mean((0, 1)).tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--continuation-updates", type=int, default=0)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new diagnostic directory; existing results are preserved")
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    settings = json.loads((args.run_dir / "settings.json").read_text())
    physical, algorithm = Config(**settings["physical"]), PPOConfig(**settings["ppo"])
    if physical.task != "ghz4":
        raise ValueError("This study is limited to GHZ4")
    model = FeedbackModel(physical)
    trainer = PPO(model, algorithm)
    key, init_key = jax.random.split(jax.random.PRNGKey(settings["seed"]))
    initial = trainer.initialize(init_key)
    source = serialization.from_bytes(dict(state=initial, key=key, completed=0, elapsed_seconds=0.),
                                      (args.run_dir / "checkpoint.msgpack").read_bytes())
    assert source["completed"] == algorithm.updates
    final = source["state"]
    source_hashes = {name: hashlib.sha256((args.run_dir / name).read_bytes()).hexdigest()
                     for name in ("settings.json", "checkpoint.msgpack", "evaluation.npz", "progress.jsonl")}
    manifest = dict(status="running", command=sys.argv, created_at=datetime.now(timezone.utc).isoformat(),
                    source=str(args.run_dir), source_sha256=source_hashes, physical=settings["physical"],
                    ppo=settings["ppo"], source_completed_updates=int(source["completed"]),
                    continuation_updates=args.continuation_updates,
                    continuation_seeds=[20261104, 20261105], evaluation_seed=200042, evaluation_episodes=1000,
                    optimizer="Fresh Adam and step 0 in both arms; original final weights; linear LR 5e-5 over 20000 updates",
                    selection="All preset arms; final checkpoint only; all 1000 trajectories",
                    scope="Local mechanism diagnosis, not a paper reproduction or a replacement primary score")
    write_json(args.output / "run.json", manifest)

    # Analytic checks at the two states central to the stagnation question.
    zero = reward_moments(model, np.eye(16)[:1])
    target = reward_moments(model, np.asarray(model.arrays["target"])[None])
    np.testing.assert_allclose([zero["expected_reward_mean"], zero["mean_conditional_variance"]], [-1, 3], atol=2e-6)
    np.testing.assert_allclose([target["expected_reward_mean"], target["mean_conditional_variance"]], 0, atol=2e-6)
    analysis = dict(initial_state_reward=zero, target_state_reward=target, archived={}, interventions={})
    count = settings["eval_episodes"]
    seed = settings["seed"] + 100000
    replay = replay_function(model, seed, count)
    arrays = {}
    for label, name in [("initial", "initial.npz"), ("update20", "benchmark20/evaluation.npz"), ("final", "evaluation.npz")]:
        with np.load(args.run_dir / name, allow_pickle=False) as data:
            saved = dict(data)
        psi, trajectory = jax.device_get(replay(jnp.asarray(saved["control"])))
        for field in ("energy", "fidelity", "reward"):
            # Extra premeasurement outputs can change float32 XLA fusion.
            # Projective outcomes must still match exactly.
            np.testing.assert_allclose(trajectory[field], saved[field], rtol=1e-6,
                                       atol=0 if field == "reward" else 5e-6)
        item = state_summary(model, psi, trajectory)
        item["replay_max_abs_difference"] = {k: float(abs(trajectory[k] - saved[k]).max())
                                              for k in ("energy", "fidelity", "reward")}
        if label != "update20":
            item["policy"] = policy_outputs(trainer, initial.params if label == "initial" else final.params, seed, count)
        analysis["archived"][label] = item
        arrays[label + "_terminal_state"] = psi
        if label == "final":
            controls = saved["control"]
    # Hold recorded beta/alpha sequences fixed. These isolate physical changes,
    # not a controller reacting to new observations or a newly trained policy.
    for beta_scale, alpha_scale in [(1, 0), (1, .25), (1, .5), (1, 1), (0, 1), (.5, 1), (2, 1)]:
        changed = controls.copy()
        changed[:, :, :4] = np.clip(changed[:, :, :4] * beta_scale, -5, 5)
        changed[:, :, 4:] *= alpha_scale
        psi, trajectory = jax.device_get(replay(jnp.asarray(changed)))
        label = f"beta{beta_scale:g}_alpha{alpha_scale:g}"
        analysis["interventions"][label] = state_summary(model, psi, trajectory)
        arrays[label + "_fidelity"] = trajectory["fidelity"]
    progress = [json.loads(line) for line in (args.run_dir / "progress.jsonl").read_text().splitlines()]
    analysis["training_milestones"] = [r for r in progress if r["update"] in
                                        (1, 20, 100, 200, 500, 1000, 2000, 4000, 10000, 15000, 20000)]
    analysis["limits"] = ["Archived evaluations reuse seed100042; interventions reuse its random numbers and recorded actions.",
                          "Interventions are open-loop replay, not closed-loop performance or retraining.",
                          "Variance decomposition conditions on the simulated terminal state; it is not policy-gradient SNR.",
                          "Only initial, update20 evaluation and final weights/trajectories are available; no intermediate model selection."]
    write_json(args.output / "analysis.json", analysis)
    np.savez_compressed(args.output / "replay.npz", **arrays)
    print(json.dumps({"analysis_saved": str(args.output), "final": analysis["archived"]["final"]}), flush=True)

    if args.continuation_updates:
        expected_trainer = PPO(ExpectedRewardModel(physical), algorithm)
        # At identical parameters and RNG, only terminal reward must differ.
        def probe(t):
            return jax.jit(lambda p: t.rollout(p, jax.random.PRNGKey(3), 4)[1])(final.params)
        shot_probe, expected_probe = jax.device_get((probe(trainer), probe(expected_trainer)))
        for k in ("obs", "control", "energy", "fidelity"):
            np.testing.assert_array_equal(shot_probe[k], expected_probe[k])
        np.testing.assert_allclose(expected_probe["reward"][-1], -4 - expected_probe["energy"][-1], atol=2e-6)
        np.testing.assert_array_equal(expected_probe["reward"][:-1], 0)
        eval_key = jax.random.PRNGKey(manifest["evaluation_seed"])
        base_eval = jax.device_get(trainer.evaluate(final.params, eval_key, 1000))
        np.savez_compressed(args.output / "continuation-start.npz", **base_eval)
        continuation = {}
        for mode, t in [("single_shot", trainer), ("expected_energy", expected_trainer)]:
            # initialize() creates zero Adam moments and optimizer step zero.
            template = t.initialize(init_key).replace(params=final.params)
            assert int(template.step) == 0
            for seed in manifest["continuation_seeds"]:
                directory = args.output / f"{mode}-{seed}"
                directory.mkdir()
                state, key = template, jax.random.PRNGKey(seed)
                arm_start = time.perf_counter()
                for update in range(1, args.continuation_updates + 1):
                    state, key, stats = t.update(state, key)
                    stats = jax.device_get(stats)
                    if not all(np.isfinite(np.asarray(v)).all() for v in stats.values()):
                        raise FloatingPointError("Non-finite continuation statistics")
                    if update == 1 or update % 50 == 0 or update == args.continuation_updates:
                        record = {k: np.asarray(v).tolist() for k, v in stats.items()}
                        record.update(update=update, elapsed_seconds=time.perf_counter() - arm_start)
                        with (directory / "progress.jsonl").open("a") as f:
                            f.write(json.dumps(record) + "\n")
                        print(json.dumps(dict(arm=directory.name, **record)), flush=True)
                evaluation = jax.device_get(trainer.evaluate(state.params, eval_key, 1000))
                np.savez_compressed(directory / "evaluation.npz", **evaluation)
                (directory / "checkpoint.msgpack").write_bytes(serialization.to_bytes(
                    dict(state=state, key=key, completed=args.continuation_updates)))
                f = evaluation["fidelity"][-1].astype(np.float64)
                delta = f - base_eval["fidelity"][-1].astype(np.float64)
                metrics = dict(mode=mode, seed=seed, updates=args.continuation_updates,
                               episodes=args.continuation_updates * algorithm.envs,
                               fidelity_mean=float(f.mean()), fidelity_sd=float(f.std(ddof=1)),
                               energy_mean=float(evaluation["energy"][-1].mean()),
                               above_half_count=int((f > .5 + 1e-6).sum()),
                               paired_change_mean=float(delta.mean()), paired_change_se=float(delta.std(ddof=1)/np.sqrt(len(f))),
                               elapsed_seconds=time.perf_counter() - arm_start)
                write_json(directory / "metrics.json", metrics)
                continuation[directory.name] = metrics
        write_json(args.output / "continuation.json", dict(
            start_fidelity_mean=float(base_eval["fidelity"][-1].mean()), arms=continuation,
            limits=["Two continuation RNG seeds from ONE failed final policy; not two independent full training runs.",
                    "Both arms reset optimizer and learning rate; neither is ordinary resume at the exhausted schedule.",
                    "Expected reward uses state information unavailable to an experiment; objective mean is unchanged.",
                    "A short continuation only tests local recovery; failure does not rule out a benefit from scratch.",
                    "All arms use seed200042 and 1000 episodes; no checkpoint, trajectory or arm selection."]))
    for name, digest in source_hashes.items():
        assert hashlib.sha256((args.run_dir / name).read_bytes()).hexdigest() == digest
    manifest.update(status="passed", exit_code=0, elapsed_seconds=time.perf_counter() - started)
    write_json(args.output / "run.json", manifest)


if __name__ == "__main__":
    main()
