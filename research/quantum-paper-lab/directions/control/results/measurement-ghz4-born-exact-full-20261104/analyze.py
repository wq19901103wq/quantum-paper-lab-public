"""Final-only GHZ comparison for the preset Born-exact full-training study."""
from pathlib import Path
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig
from diagnose_ghz_stagnation import replay_function, state_summary, policy_outputs, write_json


def read_npz(path):
    with np.load(path, allow_pickle=False) as data:
        return {k: data[k] for k in data.files}


def difference(a, b):
    delta = np.asarray(a, np.float64) - np.asarray(b, np.float64)
    return dict(mean=float(delta.mean()), se=float(delta.std(ddof=1) / np.sqrt(delta.size)))


def main():
    directory = Path(__file__).resolve().parent
    original = ROOT / "results/measurement-ghz4-cpl06-20261103"
    prior = ROOT / "results/measurement-ghz4-born-exact-20261104"
    run = json.loads((directory / "run.json").read_text())
    settings = json.loads((directory / "settings.json").read_text())
    study = json.loads((directory / "study.json").read_text())
    assert run["status"] == "passed" and run["completed_updates"] == 20000
    assert settings["physical"]["measurement_rule"] == "born_exact"
    for filename, digest in {**study["source_files_sha256"], **study["code_sha256"]}.items():
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest
    output = directory / "final-comparison"
    output.mkdir(exist_ok=False)
    start = time.perf_counter()
    manifest = dict(status="running", paper_reproduced=False,
                    selection=study["selection"], study=str(directory / "study.json"),
                    evaluation_seeds=[100042, 200042, 300042], episodes_per_seed=1000,
                    new_closed_loop_evaluations=3000, training_updates=0,
                    source_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in (directory / "checkpoint.msgpack", directory / "evaluation.npz",
                                             prior / "comparison.json", directory / "study.json")})
    write_json(output / "run.json", manifest)
    try:
        model = FeedbackModel(Config(**settings["physical"]))
        trainer = PPO(model, PPOConfig(**settings["ppo"]))
        key, init_key = jax.random.split(jax.random.PRNGKey(42))
        initial = trainer.initialize(init_key)
        template = dict(state=initial, key=key, completed=0, elapsed_seconds=0.)
        checkpoints = [serialization.from_bytes(template, (d / "checkpoint.msgpack").read_bytes())
                       for d in (directory, original)]
        assert all(c["completed"] == 20000 for c in checkpoints)
        new_params, old_params = [c["state"].params for c in checkpoints]
        replay = {seed: replay_function(model, seed, 1000) for seed in manifest["evaluation_seeds"]}
        summaries, fidelities = {}, {}

        def summarize(label, seed, data):
            psi, trajectory = jax.device_get(replay[seed](jnp.asarray(data["control"])))
            for field in ("energy", "fidelity", "reward"):
                np.testing.assert_allclose(trajectory[field], data[field], rtol=1e-6,
                                           atol=0 if field == "reward" else 5e-6)
            if "terminal_state" in data:
                np.testing.assert_allclose(psi, data["terminal_state"], rtol=1e-5, atol=3e-6)
            f = data["fidelity"][-1].astype(np.float64)
            e = data["energy"][-1].astype(np.float64)
            coherent = (psi[:, 0] * psi[:, -1].conj()).real.astype(np.float64)
            populations = abs(psi.astype(np.complex128)) ** 2
            np.testing.assert_allclose(.5 * (populations[:, 0] + populations[:, -1]) + coherent,
                                       f, atol=2e-6, rtol=1e-6)
            item = state_summary(model, psi, trajectory)
            item.update(episodes=len(f), fidelity_mean=float(f.mean()), fidelity_sd=float(f.std(ddof=1)),
                        fidelity_se=float(f.std(ddof=1) / np.sqrt(len(f))),
                        fidelity_max=float(f.max()), above_half_count=int((f > .500001).sum()),
                        above_half_strict_count=int((f > .5).sum()), above_99_count=int((f > .99).sum()),
                        energy_mean=float(e.mean()), energy_sd=float(e.std(ddof=1)),
                        coherence_real_mean=float(coherent.mean()),
                        fidelity_quantiles=np.quantile(f, [0, .1, .5, .9, 1]).tolist(),
                        control_abs_mean_by_channel=abs(data["control"]).mean((0, 1)).tolist(),
                        measured_alpha_sum_quantiles=np.quantile(data["control"][:-1, :, 4:].sum(-1),
                                                                  [0, .1, .5, .9, 1]).tolist(),
                        measured_alpha_saturation_by_channel=(abs(data["control"][:-1, :, 4:]) >= 4.999)
                                                              .mean((0, 1)).tolist())
            summaries.setdefault(label, {})[str(seed)] = item
            fidelities.setdefault(label, {})[seed] = f
            np.savez_compressed(output / f"{label}-{seed}.npz", **{**data, "terminal_state": psi},
                                p0_before_measure=trajectory["p0_before_measure"],
                                p0_after_measure=trajectory["p0_after_measure"])
            print(json.dumps(dict(policy=label, seed=seed, fidelity=item["fidelity_mean"],
                                  p0000=item["p0000_mean"], p1111=item["p1111_mean"])), flush=True)

        for label, filename in (("retrained", "evaluation"), ("initial", "initial"),
                                ("zero_feedback", "zero_feedback")):
            summarize(label, 100042, read_npz(directory / f"{filename}.npz"))
        old_main = jax.device_get(trainer.evaluate(old_params, jax.random.PRNGKey(100042), 1000))
        summarize("original", 100042, old_main)
        for seed in (200042, 300042):
            new = jax.device_get(trainer.evaluate(new_params, jax.random.PRNGKey(seed), 1000))
            summarize("retrained", seed, new)
            summarize("original", seed, read_npz(prior / "original" / f"born_exact-{seed}.npz"))
        paired = {str(seed): difference(fidelities["retrained"][seed], fidelities["original"][seed])
                  for seed in manifest["evaluation_seeds"]}
        paired["supplemental_pooled"] = difference(
            np.concatenate([fidelities["retrained"][s] for s in (200042, 300042)]),
            np.concatenate([fidelities["original"][s] for s in (200042, 300042)]))
        archived = read_npz(original / "evaluation.npz")["fidelity"][-1].astype(np.float64)
        result = dict(policies=summaries, retrained_minus_original_born=paired,
                      original_measurement_change_primary=difference(fidelities["original"][100042], archived),
                      original_s4_s5_primary_fidelity=float(archived.mean()), paper_fidelity=.9979,
                      paper_minus_retrained_primary=.9979-float(fidelities["retrained"][100042].mean()),
                      final_policy_outputs=policy_outputs(trainer, new_params, 100042, 1000),
                      limitations=study["limitations"] + [
                          "Paired SE describes fixed-policy test trajectories, not training-seed variability.",
                          "Matching random streams does not mean identical physical trajectories."])
        write_json(output / "comparison.json", result)
        for filename, digest in {**study["source_files_sha256"], **study["code_sha256"],
                                 **manifest["source_sha256"]}.items():
            assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == digest
        manifest.update(status="passed", exit_code=0, source_files_unchanged=True,
                        elapsed_seconds=time.perf_counter()-start)
        write_json(output / "run.json", manifest)
    except Exception as exc:
        manifest.update(status="failed", error=repr(exc), elapsed_seconds=time.perf_counter()-start)
        write_json(output / "run.json", manifest)
        raise


if __name__ == "__main__":
    main()
