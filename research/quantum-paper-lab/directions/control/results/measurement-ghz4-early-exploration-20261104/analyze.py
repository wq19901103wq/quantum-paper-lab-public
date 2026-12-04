"""Final-only analysis of the preset early-exploration intervention.

Reuse archived evaluations wherever available. No training or model selection.
"""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import sys
import time

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig
from diagnose_ghz_stagnation import replay_function, state_summary, policy_outputs, write_json
from diagnose_ghz_exploration import change

SEEDS = (100042, 200042, 300042)
FIELDS = ("energy", "fidelity", "control", "reward")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def training_summary(normal, raised):
    records = {}
    for label, directory in (("normal", normal), ("early_floor03", raised)):
        rows = [json.loads(line) for line in (directory / "progress.jsonl").read_text().splitlines()]
        # A resumed run may have logged updates after its last checkpoint.
        records[label] = {r["update"]: r for r in rows if r["update"] <= 20000}
    early = records["early_floor03"]
    assert sorted(early) == list(range(1, 20001)), "Every completed update must be logged"
    fields = ("action_abs", "action_saturation", "energy", "fidelity", "losses", "reward")
    same, first_different = [], None
    for update, row in sorted(records["normal"].items()):
        identical = all(np.array_equal(row[k], early[update][k]) for k in fields)
        if identical and first_different is None:
            same.append(update)
        elif not identical and first_different is None:
            first_different = update
    blocks = []
    for lower in range(1, 20001, 500):
        batch = [early[u] for u in range(lower, lower + 500)]
        blocks.append(dict(first_update=lower, last_update=lower+499,
                           fidelity_mean=float(np.mean([r["fidelity"] for r in batch])),
                           fidelity_max=max(r["fidelity_max"] for r in batch),
                           above_half_count=sum(r["fidelity_above_half"] for r in batch)))
    return dict(completed_updates=20000, episodes=20000*512, environment_steps=20000*512*10,
                early_fidelity_max=max(r["fidelity_max"] for r in early.values()),
                early_above_half_count=sum(r["fidelity_above_half"] for r in early.values()),
                early_discovery_updates=[dict(update=u, count=r["fidelity_above_half"],
                                              maximum=r["fidelity_max"])
                                         for u,r in sorted(early.items()) if r["fidelity_above_half"]],
                above_half_threshold=.500001, early_blocks=blocks,
                identical_shared_prefix_updates=same, first_different_shared_update=first_different,
                prefix_note="Only archived normal log points are compared; this does not locate the exact first floor activation.",
                normal_full_training_discovery_count=None,
                normal_log_note="Normal archive has sparse means, without per-update maxima/counts or channel std; no missing history is inferred.",
                early_std_milestones={str(u):early[u]["std_by_channel"] for u in
                                      (1,100,200,300,500,1000,2000,5000,10000,15000,20000)})


def summarize(model, values, psi, trajectory):
    f = values["fidelity"][-1].astype(np.float64)
    energy = values["energy"][-1].astype(np.float64)
    coherent = (psi[:, 0] * psi[:, -1].conj()).real.astype(np.float64)
    populations = abs(psi.astype(np.complex128))**2
    np.testing.assert_allclose(.5*(populations[:, 0]+populations[:, -1])+coherent,
                               f, rtol=1e-6, atol=2e-6)
    item = state_summary(model, psi, trajectory)
    item.update(episodes=len(f), fidelity_mean=float(f.mean()),
                fidelity_se=float(f.std(ddof=1)/np.sqrt(len(f))), fidelity_max=float(f.max()),
                above_half_strict_count=int((f > .5).sum()), above_99_count=int((f > .99).sum()),
                energy_mean=float(energy.mean()),
                energy_sd=float(energy.std(ddof=1)),
                energy_se=float(energy.std(ddof=1)/np.sqrt(len(energy))),
                coherence_real_mean=float(coherent.mean()),
                fidelity_quantiles=np.quantile(f, [0,.1,.5,.9,1]).tolist(),
                control_abs_mean_by_channel=abs(values["control"]).mean((0,1)).tolist(),
                measured_alpha_sum_quantiles=np.quantile(values["control"][:-1,:,4:].sum(-1),
                                                          [0,.1,.5,.9,1]).tolist())
    return item


def main():
    study = json.loads((HERE / "study.json").read_text())
    normal = ROOT / study["baseline"]
    raised = HERE / study["intervention"]
    late = HERE.parent / "measurement-ghz4-exploration-20261104"
    settings = json.loads((raised / "settings.json").read_text())
    normal_settings = json.loads((normal / "settings.json").read_text())
    training_run = json.loads((raised / "run.json").read_text())
    assert training_run["status"] == "passed" and training_run["completed_updates"] == 20000
    assert settings["physical"] == study["physical"] == normal_settings["physical"]
    assert settings["ppo"] == study["ppo"]
    assert settings["seed"] == normal_settings["seed"] == study["train_seed"]
    algorithm = PPOConfig(**normal_settings["ppo"])
    assert replace(algorithm, feedback_std_floor=.3) == PPOConfig(**settings["ppo"])
    hashes = {ROOT / name:value for name,value in study["source_files_sha256"].items()}
    hashes.update({ROOT / "scripts" / name:value for name,value in study["code_sha256"].items()})
    for path, value in hashes.items():
        assert digest(path) == value, str(path)
    for name in ("study.json", "analyze.py", "floor03/checkpoint.msgpack", "floor03/evaluation.npz",
                 "floor03/settings.json", "floor03/progress.jsonl", "floor03/run.json"):
        hashes[HERE / name] = digest(HERE / name)
    output = HERE / "final-comparison"
    output.mkdir(exist_ok=False)
    started = time.perf_counter()
    manifest = dict(status="running", paper_reproduced=False, selection=study["selection"],
                    evaluation_seeds=list(SEEDS), episodes_per_seed=1000, training_updates=0,
                    new_closed_loop_evaluation_episodes=0, reused_evaluation_episodes=0,
                    provenance={})
    write_json(output / "run.json", manifest)
    try:
        model = FeedbackModel(Config(**settings["physical"]))
        trainers = {rule:PPO(model, replace(algorithm, feedback_std_floor=floor))
                    for rule,floor in (("normal",0.), ("floor03",.3))}
        key, init_key = jax.random.split(jax.random.PRNGKey(study["train_seed"]))
        initial = trainers["normal"].initialize(init_key)
        template = dict(state=initial, key=key, completed=0, elapsed_seconds=0.)
        weights = {}
        for label, directory in (("normal",normal), ("early_floor03",raised)):
            checkpoint = serialization.from_bytes(template, (directory / "checkpoint.msgpack").read_bytes())
            assert checkpoint["completed"] == 20000
            weights[label] = checkpoint["state"].params
        replays = {seed:replay_function(model, seed, 1000) for seed in SEEDS}
        policies, fidelities = {}, {}
        for label, params in weights.items():
            policies[label], fidelities[label] = {}, {}
            for rule, trainer in trainers.items():
                records, data = {}, {}
                for seed in SEEDS:
                    source = None
                    if label == "normal":
                        if rule == "normal":
                            source = normal / "final-comparison" / f"retrained-{seed}.npz"
                        elif seed != SEEDS[0]:
                            source = late / "frozen" / f"floor03-{seed}.npz"
                    elif rule == "floor03" and seed == SEEDS[0]:
                        source = raised / "evaluation.npz"
                    saved_state = None
                    if source is not None:
                        hashes[source] = digest(source)
                        with np.load(source, allow_pickle=False) as saved:
                            values = {k:saved[k] for k in FIELDS}
                            if "terminal_state" in saved:
                                saved_state = saved["terminal_state"]
                        manifest["reused_evaluation_episodes"] += 1000
                    else:
                        values = jax.device_get(trainer.evaluate(params, jax.random.PRNGKey(seed), 1000))
                        manifest["new_closed_loop_evaluation_episodes"] += 1000
                    psi, trajectory = jax.device_get(replays[seed](jnp.asarray(values["control"])))
                    for field in ("energy", "fidelity", "reward"):
                        np.testing.assert_allclose(trajectory[field], values[field], rtol=1e-6,
                                                   atol=0 if field == "reward" else 5e-6)
                    if saved_state is not None:
                        np.testing.assert_allclose(psi, saved_state, rtol=1e-5, atol=3e-6)
                    records[str(seed)] = summarize(model, values, psi, trajectory)
                    data[seed] = (values, psi, trajectory)
                    name = f"{label}-{rule}-{seed}"
                    manifest["provenance"][name] = str(source.relative_to(ROOT)) if source else "new evaluation"
                    np.savez_compressed(output / f"{name}.npz", **values, terminal_state=psi)
                    print(json.dumps(dict(policy=label, sampling=rule, seed=seed,
                                          fidelity=records[str(seed)]["fidelity_mean"])), flush=True)
                supplemental = SEEDS[1:]
                pooled = {k:np.concatenate([data[s][0][k] for s in supplemental], axis=1) for k in FIELDS}
                states = np.concatenate([data[s][1] for s in supplemental])
                trajectories = {k:np.concatenate([data[s][2][k] for s in supplemental], axis=1)
                                for k in data[supplemental[0]][2]}
                policies[label][rule] = dict(per_seed=records,
                    supplemental_pooled=summarize(model, pooled, states, trajectories),
                    primary_policy_outputs=policy_outputs(trainer, params, SEEDS[0], 1000))
                fidelities[label][rule] = {s:data[s][0]["fidelity"][-1].astype(float) for s in SEEDS}
                fidelities[label][rule]["supplemental_pooled"] = pooled["fidelity"][-1].astype(float)
        comparisons = {}
        for seed in (*SEEDS, "supplemental_pooled"):
            a, b = fidelities["early_floor03"], fidelities["normal"]
            comparisons[str(seed)] = dict(
                native_early_minus_normal=change(a["floor03"][seed], b["normal"][seed]),
                common_normal_early_minus_normal=change(a["normal"][seed], b["normal"][seed]),
                common_floor_early_minus_normal=change(a["floor03"][seed], b["floor03"][seed]),
                normal_weights_noise_effect=change(b["floor03"][seed], b["normal"][seed]),
                early_weights_noise_effect=change(a["floor03"][seed], a["normal"][seed]))
        result = dict(paper_reproduced=False, paper_fidelity=study["paper_target"]["ghz4_fidelity"],
                      zero_feedback_fidelity=.5, policies=policies, comparisons=comparisons,
                      training=training_summary(normal, raised), limitations=study["limitations"] + [
                          "SE describes trajectories conditional on each fixed policy, not training-seed variation.",
                          "Matched random streams do not imply identical physical trajectories.",
                          "No exact floor-activation time can be recovered from sparse normal logs."])
        write_json(output / "comparison.json", result)
        for path, value in hashes.items():
            assert digest(path) == value, str(path)
        assert manifest["new_closed_loop_evaluation_episodes"] == 6000
        assert manifest["reused_evaluation_episodes"] == 6000
        manifest.update(status="passed", exit_code=0, source_files_unchanged=True,
                        source_sha256={str(p.relative_to(ROOT)):h for p,h in hashes.items()},
                        elapsed_seconds=time.perf_counter()-started)
        write_json(output / "run.json", manifest)
    except BaseException as exc:
        manifest.update(status="failed", error=repr(exc), elapsed_seconds=time.perf_counter()-started)
        write_json(output / "run.json", manifest)
        raise


if __name__ == "__main__":
    main()
