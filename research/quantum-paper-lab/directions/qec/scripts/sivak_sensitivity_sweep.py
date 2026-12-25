"""Controlled sensitivity-mean sweep for the Fig. 5c gamma gap.

Single-variable probe: everything follows the fixed-sensitivity batch
(sivak_sensitivity.FixedSensitivity: MultiParamError default irreducible
noise, plain x-axis, shared floors), only the per-parameter sensitivity mean
mean_omega changes. The omega random pattern (seed 100+d) is identical
across scales, and every scale reuses the batch key 1e6*d+3e4*p so initial
controls and perturbation streams coincide across scales.

Existing anchor points (same pattern, different means):
  pilot batch P=1:  mean 0.004     (sivak-arity-transfer Pilot protocol)
  pilot batch P=10: mean 4e-4
  fixed batch P=1,10: mean 4e-3/30 ~= 1.333e-4
The paper red lines are 8.0197 (P=1) and 3.0309 (P=10). Note the pilot batch's
nominal means carry the calibration factor 1.32227 (pilot P=10: 5.29e-4), so
cross-batch comparisons are not same-mean.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

import sivak_static as sim
from sivak_scaling import write_csv
from sivak_sensitivity import SAMPLES

SWEEP = {
    10: (1e-3, 2e-3, 4e-3),
    1: (8e-3, 2e-2, 4e-2),
}
RATES_REF = "reference.csv"


class ScaledSensitivity(sim.Memory):
    """Fixed-sensitivity batch memory with a scaled omega mean."""

    def __init__(self, d, p, mean_omega):
        super().__init__(d, p)
        base_mean = float(self.model.omega.mean())
        self.model.omega[:] = self.model.omega * (mean_omega / base_mean)
        actual = float(self.model.omega.mean())
        if not np.isclose(actual, mean_omega, rtol=1e-12):
            raise ValueError(f"omega mean {actual} != requested {mean_omega}")
        self.mean_omega = actual

    def measure(self, rates, epoch, seed, *, shots=None):
        if shots is None:
            shots = 2**20 if epoch == sim.EPOCHS else SAMPLES[self.d]
        return super().measure(rates, epoch, seed, shots=shots)


def train_one(job, *, out):
    d, p, mean_omega = job
    tag = f"P{p}_d{d}_w{mean_omega:g}"
    root = out/tag
    root.mkdir(parents=True, exist_ok=True)
    if (root/"failed.txt").exists():
        print(tag, "previously failed, skipping", flush=True)
        return
    job_dir = root/f"P{p}_d{d}"
    if (job_dir/"completed.csv").exists():
        print(tag, "already complete", flush=True)
        return
    ref = root/RATES_REF
    if not ref.exists():
        env = ScaledSensitivity(d, p, mean_omega)
        row = env.measure(env.model.irreducible_error, -1, d*10**6+p*30000+29999, shots=2**22)
        write_csv(root/"reference.tmp", [row])
        (root/"reference.tmp").replace(ref)
    try:
        sim.train((root, d, p), memory_cls=lambda dd, pp: ScaledSensitivity(dd, pp, mean_omega),
                  checkpoint=False, key=1_000_000*d+30_000*p)
    except ValueError as exc:
        (root/"failed.txt").write_text(f"{type(exc).__name__}: {exc}\n")
        print(tag, "FAILED:", exc, flush=True)
        return
    print(tag, "done", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--workers", type=int, default=6)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [(d, p, w) for p, means in SWEEP.items() for w in means for d in (3, 5, 7)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(train_one, out=args.out), jobs))
    print("sweep complete:", len(jobs), "runs")


if __name__ == "__main__":
    main()
