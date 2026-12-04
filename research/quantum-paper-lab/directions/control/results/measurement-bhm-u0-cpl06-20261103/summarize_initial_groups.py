"""Group the saved final evaluation by its original initial-state draws.

Run from control with ../compilation/.venv/bin/python. No new trajectories.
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
metrics = json.loads((HERE / "metrics.json").read_text())
assert run["status"] == "passed"
assert run["completed_updates"] == metrics["completed_updates"] == 20000
model = FeedbackModel(Config(**settings["physical"]))
assert model.config.task == "bhm" and model.config.interaction == 0
with np.load(HERE / "evaluation.npz", allow_pickle=False) as saved:
    fidelity = saved["fidelity"][-1].astype(np.float64)
    energy = saved["energy"][-1].astype(np.float64)
count = len(fidelity)
assert count == settings["eval_episodes"] == 1000
eval_seed = settings["seed"] + 100000

# Match PPO.rollout and FeedbackModel.reset split order exactly.
_, reset_key = jax.random.split(jax.random.PRNGKey(eval_seed))
key_init, _ = jax.random.split(reset_key)
index = jax.random.categorical(
    key_init, jnp.log(model.arrays["initial_probs"]), shape=(count,))
initial = model.arrays["initial_states"][index]
_, initial_fidelity = model.score(initial)
initial_fidelity = np.asarray(initial_fidelity)
index = np.asarray(index)
with np.load(HERE / "zero_feedback.npz", allow_pickle=False) as zero:
    # Zero-feedback U=0 dynamics preserve overlap with the target eigenstate.
    expected = np.broadcast_to(initial_fidelity, zero["fidelity"].shape)
    np.testing.assert_allclose(zero["fidelity"], expected, rtol=1e-5, atol=1e-6)
    reset_check = float(np.max(abs(zero["fidelity"] - expected)))

paper_fidelity = 0.9926  # CPL 43, 110602, Fig. 2 / accompanying text.
groups = {}
for name, mask in [("single_occupancy", index == 0), ("particle_hole", index != 0)]:
    f = fidelity[mask]
    groups[name] = dict(
        count=int(mask.sum()), energy_mean=float(energy[mask].mean()),
        fidelity_mean=float(f.mean()), fidelity_sd=float(f.std(ddof=1)),
        below_50_percent=int((f < .5).sum()), above_99_percent=int((f > .99).sum()),
        contribution_to_paper_gap_pp=float(mask.mean() * (paper_fidelity - f.mean()) * 100))
normal = groups["single_occupancy"]["fidelity_mean"]
defect = groups["particle_hole"]["fidelity_mean"]
mix_effect = (index != 0).mean() * (normal - defect) * 100
normal_gap = (paper_fidelity - normal) * 100
overall_gap = (paper_fidelity - fidelity.mean()) * 100
np.testing.assert_allclose(normal_gap + mix_effect, overall_gap, atol=1e-10)
result = dict(
    source="evaluation.npz", source_sha256=hashlib.sha256((HERE / "evaluation.npz").read_bytes()).hexdigest(),
    evaluation_seed=eval_seed, trajectories=count, new_independent_samples=0,
    reset_fidelity_check_max_abs_difference=reset_check,
    paper_fidelity=paper_fidelity, fidelity_mean=float(fidelity.mean()),
    fidelity_standard_error_pp=float(fidelity.std(ddof=1) / np.sqrt(count) * 100),
    initial_state_counts=np.bincount(index, minlength=len(model.arrays["initial_probs"])).tolist(),
    groups=groups, overall_gap_pp=float(overall_gap),
    single_occupancy_gap_pp=float(normal_gap), observed_mixture_difference_pp=float(mix_effect),
    limitations=["All original trajectories retained; groups do not change the reported score.",
                 "Observed mixture difference is arithmetic, not a causal intervention.",
                 "Single trained policy; sampling uncertainty excludes training-seed variability."])
(HERE / "initial-group-diagnostic.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
