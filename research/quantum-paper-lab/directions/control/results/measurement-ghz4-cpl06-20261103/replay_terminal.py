"""Replay this run's saved actions and evaluation randomness; no new samples.

Run with the control directory's Python. Only terminal diagnostics are saved;
the original evaluation and checkpoint remain unchanged.
"""
import hashlib
import json
from pathlib import Path
import sys

import jax
import jax.numpy as jnp
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from measurement_feedback import Config, FeedbackModel

settings = json.loads((HERE / "settings.json").read_text())
run = json.loads((HERE / "run.json").read_text())
assert run["status"] == "passed" and run["completed_updates"] == 20000
model = FeedbackModel(Config(**settings["physical"]))
saved = dict(np.load(HERE / "evaluation.npz", allow_pickle=False))
count = saved["fidelity"].shape[1]
eval_seed = settings["seed"] + 100000


@jax.jit
def replay(actions):
    # Same reset and per-step split order as PPO.rollout, including action_key.
    key, reset_key = jax.random.split(jax.random.PRNGKey(eval_seed))
    psi, _ = model.reset(reset_key, count)

    def advance(carry, item):
        psi, key = carry
        t, action = item
        key, _, dynamics_key = jax.random.split(key, 3)
        psi, _, reward, energy, fidelity = model.step(
            psi, action, dynamics_key, t == model.config.steps - 1)
        return (psi, key), dict(energy=energy, fidelity=fidelity, reward=reward)

    (psi, _), scores = jax.lax.scan(
        advance, (psi, key), (jnp.arange(model.config.steps), actions))
    return psi, scores


psi, scores = jax.device_get(replay(jnp.asarray(saved["control"])))
differences = {k: float(np.max(np.abs(scores[k] - saved[k]))) for k in scores}
for key in scores:
    np.testing.assert_allclose(scores[key], saved[key], rtol=1e-6, atol=2e-6)
psi = psi.astype(np.complex128)
coherence = psi[:, 0] * psi[:, -1].conj()
p0, p1 = abs(psi[:, 0]) ** 2, abs(psi[:, -1]) ** 2
xxxx = (psi.conj() * psi[:, ::-1]).sum(1).real
fidelity_from_components = (p0 + p1) / 2 + coherence.real
np.testing.assert_allclose(fidelity_from_components, saved["fidelity"][-1], atol=2e-6)
# Last action's alpha is not executed: terminal score precedes next measurement.
alpha = saved["control"][:-1, :, model.beta_dim:].astype(np.float64)
beta = saved["control"][:, :, :model.beta_dim].astype(np.float64)
result = dict(
    source="evaluation.npz", source_sha256=hashlib.sha256((HERE / "evaluation.npz").read_bytes()).hexdigest(),
    evaluation_seed=eval_seed, trajectories=count, new_independent_samples=0,
    replay_max_abs_difference=differences,
    population_0000_mean=float(p0.mean()), population_1111_mean=float(p1.mean()),
    coherence_real_mean=float(coherence.real.mean()), coherence_abs_mean=float(abs(coherence).mean()),
    xxxx_mean=float(xxxx.mean()), fidelity_from_components_mean=float(fidelity_from_components.mean()),
    norm_max_abs_error=float(np.max(abs((abs(psi)**2).sum(1) - 1))),
    executed_alpha_steps=model.config.steps - 1, clip_threshold=4.999,
    executed_alpha_clip_fraction_by_channel=(abs(alpha) >= 4.999).mean((0, 1)).tolist(),
    executed_alpha_sum_quantiles=dict(zip(["p10", "p50", "p90"], np.quantile(alpha.sum(-1), [.1, .5, .9]).tolist())),
    beta_abs_mean_by_channel=abs(beta).mean((0, 1)).tolist(),
    limitations=["Single trained policy; replay reuses all original evaluation trajectories.",
                 "Endpoint and action statistics describe failure, not causal attribution to clipping or exploration."])
(HERE / "terminal-diagnostic.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
