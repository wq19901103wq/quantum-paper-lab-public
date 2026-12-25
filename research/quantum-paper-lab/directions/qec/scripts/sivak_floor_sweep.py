"""Controlled floor-noise scan for the Fig. 5c gamma gap.

Single-variable probes on top of the fixed-sensitivity protocol (exact
mean_omega = 4e-3/30, batch key 1e6*d+3e4*p, plain x-axis, fixed decoder):

* level arms: irreducible_error scaled by c in {0.5, 1, 2, 4} (per-gate
  pattern unchanged, mean scaled).
* pattern arm: at c=1, replace the uniform floor with the pilot batch's
  two-level gate-class pattern (1 for the first 2d^2-1 positions, 2 for the
  rest), normalised to the same mean — isolates pattern shape from level.

Saturation failures are recorded in failed.txt and do not abort the scan.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

import sivak_static as sim
from sivak_joint import pattern
from sivak_scaling import write_csv
from sivak_sensitivity import SAMPLES

LEVELS = (0.5, 1.0, 2.0, 4.0)
PATTERN_TAG = "gatepattern"
REFERENCE_W = 4e-3 / 30.0


class FloorScaled(sim.Memory):
    """Fixed-sensitivity memory with a scaled or re-patterned floor."""

    def __init__(self, d, p, floor_scale=1.0, gate_pattern=False):
        super().__init__(d, p)
        base_mean = float(self.model.omega.mean())
        self.model.omega[:] = self.model.omega * (REFERENCE_W / base_mean)
        floor = self.model.irreducible_error
        if gate_pattern:
            w = pattern(self, 2) / 0.001
            floor = float(floor.mean()) * w / float(w.mean())
        else:
            floor = floor * floor_scale
        if np.any(floor <= 0):
            raise ValueError("floor must stay positive")
        self.model.irreducible_error[:] = floor
        self.floor_mean = float(floor.mean())

    def measure(self, rates, epoch, seed, *, shots=None):
        # Match the sensitivity-batch evaluation budget (SAMPLES[d]); the
        # base class would fall back to 2**17 for every d <= 7.
        if shots is None:
            shots = 2**20 if epoch == sim.EPOCHS else SAMPLES[self.d]
        return super().measure(rates, epoch, seed, shots=shots)


def train_one(job, *, out):
    d, p, tag = job
    root = out/tag
    root.mkdir(parents=True, exist_ok=True)
    if (root/"failed.txt").exists():
        print(tag, "previously failed, skipping", flush=True)
        return
    if (root/f"P{p}_d{d}/completed.csv").exists():
        print(tag, "already complete", flush=True)
        return
    ref = root/"reference.csv"
    floor_scale = 1.0
    gate_pattern = tag.endswith(PATTERN_TAG)
    if "f" in tag.split("_")[-1]:
        floor_scale = float(tag.split("_")[-1][1:])
    if not ref.exists():
        env = FloorScaled(d, p, floor_scale, gate_pattern)
        row = env.measure(env.model.irreducible_error, -1, d*10**6+p*30000+29999, shots=2**22)
        write_csv(root/"reference.tmp", [row])
        (root/"reference.tmp").replace(ref)
    try:
        sim.train((root, d, p),
                  memory_cls=lambda dd, pp: FloorScaled(dd, pp, floor_scale, gate_pattern),
                  checkpoint=False, key=1_000_000*d+30_000*p)
    except ValueError as exc:
        (root/"failed.txt").write_text(f"{type(exc).__name__}: {exc}\n")
        print(tag, "FAILED:", exc, flush=True)
        return
    print(tag, "done", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--workers", type=int, default=8)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for p in (1, 10):
        for c in LEVELS:
            for d in (3, 5, 7):
                jobs.append((d, p, f"P{p}_d{d}_f{c:g}"))
        for d in (3, 5, 7):
            jobs.append((d, p, f"P{p}_d{d}_{PATTERN_TAG}"))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(train_one, out=args.out), jobs))
    print("floor sweep complete:", len(jobs), "runs")


if __name__ == "__main__":
    main()
