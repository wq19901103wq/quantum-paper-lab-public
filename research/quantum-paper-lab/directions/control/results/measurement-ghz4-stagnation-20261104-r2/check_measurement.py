"""One-measurement population check; no feedback/physics implementation changes.

Integrate S4/S5 with Gauss-Hermite quadrature, compared with the finite-strength
Born mixture of S3. For any diagonal complete measurement, the unconditional
population of each basis state is conserved. Inputs are ALL archived first-step
actions and the known |0000> initial state; no trajectories are selected.
"""
from itertools import product
import json
from pathlib import Path

import numpy as np


root = Path(__file__).resolve().parent
manifest = json.loads((root / "run.json").read_text())
source = root.parents[1] / manifest["source"]
with np.load(source / "evaluation.npz", allow_pickle=False) as archive:
    actions = archive["control"][0].astype(np.float64)
config = manifest["physical"]
bits = np.array(list(product((0, 1), repeat=4)))
theta = actions[:, :4] * config["dt"]
population = np.prod(np.where(bits[None] == 0, np.cos(theta[:, None])**2,
                             np.sin(theta[:, None])**2), axis=-1)
c = actions[:, 4:] @ (1 - 2 * bits).T
mean = (population * c).sum(-1)
before = population[:, 0]


def integrate(dt, order, exact=False):
    nodes, weights = np.polynomial.hermite.hermgauss(order)
    normal, weights = np.sqrt(2) * nodes, weights / np.sqrt(np.pi)
    gamma = config["strength"]
    logp = np.log(np.maximum(population, np.finfo(float).tiny))

    def at_record(center):
        record = center[:, None] + normal[None] / np.sqrt(8 * gamma * dt)
        logpost = logp[:, None] - 4 * gamma * dt * (c[:, None] - record[:, :, None])**2
        logpost -= logpost.max(-1, keepdims=True)
        posterior = np.exp(logpost)
        posterior /= posterior.sum(-1, keepdims=True)
        return posterior[:, :, 0] @ weights

    if not exact:
        return at_record(mean)
    return sum(population[:, i] * at_record(c[:, i]) for i in range(16))


rows = []
for dt in (.2, .05, .01, .002):
    approx128, approx256 = integrate(dt, 128), integrate(dt, 256)
    rows.append(dict(measurement_interval=dt, before_mean=float(before.mean()),
                     s4_s5_after_mean=float(approx256.mean()),
                     mean_population_shift=float((approx256 - before).mean()),
                     quadrature128_to256_mean_difference=float(abs(approx256.mean() - approx128.mean()))))
exact128, exact256 = integrate(config["dt"], 128, True), integrate(config["dt"], 256, True)
exact_error = float(abs(exact256 - before).max())
assert exact_error < 1e-5, exact_error
assert max(r["quadrature128_to256_mean_difference"] for r in rows) < 1e-7
report = dict(source=str(source), first_step_actions=len(actions),
              state="After the archived first Y rotations, before the first nonzero measurement",
              method="Double precision, Gaussian quadrature with 128 and 256 nodes; no Monte Carlo sampling",
              source_formula="CPL supplement 2026-10-16, S3/S4/S5, page 1",
              gamma=config["strength"], original_control_interval=config["dt"], rows=rows,
              exact_s3_born_mixture=dict(
                  after_mean=float(exact256.mean()), before_mean=float(before.mean()),
                  max_absolute_population_conservation_error=exact_error,
                  quadrature128_to256_mean_difference=float(abs(exact256.mean() - exact128.mean()))),
              limits=["This is a one-measurement numerical check, not a new controller or training result.",
                      "The smaller intervals hold the premeasurement state and alpha fixed; total duration is not matched.",
                      "S4/S5 are the published simulation approximation, so this is not an established transcription bug.",
                      "GHZ internal timestep is unknown; this does not quantify its contribution to the paper fidelity gap.",
                      "No core measurement code, saved weights, or primary result was changed."])
(root / "measurement-population.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
print(json.dumps(report, indent=2))
