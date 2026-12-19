"""Controlled Fig. 5c training with the upstream per-parameter sensitivity."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import sivak_static as sim
from sivak_scaling import write_csv

SAMPLES = {3: 2**17, 5: 2**18, 7: 2**20}
JOBS = [(d, p) for d in (7, 5, 3) for p in (10, 1)]


class FixedSensitivity(sim.Memory):
    def __init__(self, d, p):
        super().__init__(d, p)
        _, _, model = sim.dependencies()
        fixed = model.MultiParamError(distance=d, P=p, seed=100+d)
        np.testing.assert_array_equal(fixed.irreducible_error, self.model.irreducible_error)
        np.testing.assert_allclose(fixed.omega, self.model.omega*(p/30), rtol=1e-13, atol=0)
        self.model = fixed

    def measure(self, rates, epoch, seed, *, shots=None):
        if shots is None:
            shots = 2**20 if epoch == sim.EPOCHS else SAMPLES[self.d]
        return super().measure(rates, epoch, seed, shots=shots)


def train_one(job, *, environment):
    root, d, p = job
    folder = root/f"P{p}_d{d}"
    folder.mkdir(parents=True, exist_ok=True)
    ref = folder/"reference.csv"
    if not ref.exists():
        env = environment(d, p)
        row = env.measure(env.model.irreducible_error, -1, d*10**6+p*30000+29999, shots=2**22)
        write_csv(folder/"reference.tmp", [row])
        (folder/"reference.tmp").replace(ref)
    sim.train(job, memory_cls=environment, checkpoint=True)


def run(environment, description):
    from functools import partial
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--workers", type=int, default=6)
    args = cli.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(train_one, environment=environment), [(args.folder, d, p) for d, p in JOBS]))


if __name__ == "__main__":
    run(FixedSensitivity, __doc__)
