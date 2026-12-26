"""Train the five joint sensitivity and floor settings for Sivak Fig. 5c.

See the protocol for the single-factor predictions and fixed-window fits.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import sivak_static as sim
from sivak_scaling import write_csv
from sivak_sensitivity import SAMPLES

# (mean_omega, floor_scale) arms per P
ARMS = {
    1: ((8e-3, 2.0), (8e-3, 4.0), (4e-3, 4.0)),
    10: ((1e-3, 2.0), (1e-3, 4.0)),
}


class JointArm(sim.Memory):
    """Fixed-batch memory with explicit sensitivity mean and floor scale."""

    def __init__(self, d, p, mean_omega, floor_scale):
        super().__init__(d, p)
        base_mean = float(self.model.omega.mean())
        self.model.omega[:] = self.model.omega * (mean_omega / base_mean)
        self.model.irreducible_error[:] = self.model.irreducible_error * floor_scale
        self.mean_omega = float(self.model.omega.mean())
        self.floor_scale = floor_scale

    def measure(self, rates, epoch, seed, *, shots=None):
        if shots is None:
            shots = 2**20 if epoch == sim.EPOCHS else SAMPLES[self.d]
        return super().measure(rates, epoch, seed, shots=shots)


def train_one(job, *, out):
    d, p, mean_omega, floor_scale = job
    tag = f"P{p}_d{d}_w{mean_omega:g}_f{floor_scale:g}"
    root = out/tag
    root.mkdir(parents=True, exist_ok=True)
    if (root/"failed.txt").exists():
        print(tag, "previously failed, skipping", flush=True)
        return
    if (root/f"P{p}_d{d}/completed.csv").exists():
        print(tag, "already complete", flush=True)
        return
    ref = root/"reference.csv"
    if not ref.exists():
        env = JointArm(d, p, mean_omega, floor_scale)
        row = env.measure(env.model.irreducible_error, -1, d*10**6+p*30000+29999, shots=2**22)
        write_csv(root/"reference.tmp", [row])
        (root/"reference.tmp").replace(ref)
    try:
        sim.train((root, d, p),
                  memory_cls=lambda dd, pp: JointArm(dd, pp, mean_omega, floor_scale),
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
    jobs = [(d, p, w, f) for p, arms in ARMS.items() for w, f in arms for d in (3, 5, 7)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(train_one, out=args.out), jobs))
    print("Joint sweep jobs processed:", len(jobs))


if __name__ == "__main__":
    main()
