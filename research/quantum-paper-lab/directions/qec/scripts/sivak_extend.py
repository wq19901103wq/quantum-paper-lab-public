"""Extend the archived Fig. 5c pilot trainings from 500 to --epochs (default 2000).

Seeds fresh output folders from the archived pilot checkpoints (state.npz plus
training/evaluation/reference CSVs, and rates_*.npy for the P=30 PilotMemory
cache), monkeypatches sivak_static.EPOCHS, and resumes sivak_static.train with
checkpoint=True. The archived 500-epoch results stay untouched.

Resume semantics (sivak_static.train): rows with epoch < 500 are reloaded,
epochs 500..2000 are trained and evaluated. For P=1,10 the epoch-500
evaluation is re-measured with the non-final sample budget SAMPLES[d] (the
archived row used the 2**20 final budget), because sivak_arity_transfer.Pilot
keys the final budget on sim.EPOCHS. For P=30 the PilotMemory cache returns
the archived epoch-500 row (rates_500.npy is copied for validation). The
final evaluation.csv therefore holds epochs 0..2000 without duplicates.
"""
import argparse
import shutil
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import sivak_static as sim
from sivak_threshold import PilotMemory

ROOT = Path(__file__).resolve().parent.parent
SENSITIVITY_PILOT = ROOT/"results/sivak-sensitivity-20261219/pilot"
THRESHOLD_PILOT = ROOT/"results/rl-qec-threshold-20261214/pilot"
SMALL = [(d, p) for d in (3, 5, 7) for p in (1, 10)]
JOBS = SMALL + [(d, 30) for d in (3, 5, 7)]


def source(d, p):
    return (SENSITIVITY_PILOT if p != 30 else THRESHOLD_PILOT)/f"P{p}_d{d}"


def seed(target, d, p):
    """Copy the archived pilot checkpoint into target. Idempotent and strict.

    Refuses to write through symlinks (target itself or its parent) so an
    archived original can never be overwritten, and raises if any archived
    source file is missing instead of silently skipping.
    """
    if target.is_symlink() or target.parent.is_symlink():
        raise ValueError(f"refusing to seed through a symlink: {target}")
    src = source(d, p)
    names = ["state.npz", "training.csv", "evaluation.csv"]
    if p != 30:
        names.append("reference.csv")
    missing = [name for name in names if not (src/name).exists()]
    if p == 30 and not (src/"rates_500.npy").exists():
        missing.append("rates_500.npy")
    if missing:
        raise FileNotFoundError(f"archived pilot {src} is missing {missing}")
    target.mkdir(parents=True, exist_ok=True)
    for name in names:
        if not (target/name).exists():
            shutil.copy2(src/name, target/name)
    if p == 30:
        for f in sorted(src.glob("rates_*.npy")):
            if not (target/f.name).exists():
                shutil.copy2(f, target/f.name)


def memory_cls_for(out, p):
    if p != 30:
        from sivak_arity_transfer import Pilot
        return Pilot
    return partial(PilotMemory, folder=out/"pilot")


def extend(job, *, out, epochs):
    d, p = job
    train_root = out/"pilot" if p == 30 else out
    seed(train_root/f"P{p}_d{d}", d, p)
    sim.EPOCHS = epochs
    sim.train((train_root, d, p), memory_cls=memory_cls_for(out, p), checkpoint=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--epochs", type=int, default=2000)
    cli.add_argument("--workers", type=int, default=6)
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    # PilotMemory for P=30 reads the original run from out/P30_d{d}.
    # Relative targets keep the tree movable across machines and checkouts.
    for d in (3, 5, 7):
        link = args.out/f"P30_d{d}"
        if not link.exists():
            link.symlink_to(Path("..")/"rl-qec-threshold-20261214"/f"P30_d{d}")
    (args.out/"pilot").mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(partial(extend, out=args.out, epochs=args.epochs), JOBS))
    print("extended all jobs to", args.epochs, "epochs")


if __name__ == "__main__":
    main()
