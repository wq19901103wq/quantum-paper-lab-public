"""Diagnostic only: delete one equal block of trajectories at a time, refit tau."""
import argparse
from pathlib import Path

import numpy as np
from prepare_peters_v1 import BLOCK, GRID, MODELS, read_batch
from peters_v1 import cooling, write_csv


def refits(blocks):
    valid = np.isfinite(blocks) & (blocks > 0)
    x = np.where(valid, blocks, 0.)
    moments = np.stack([x.sum(axis=1), (x*x).sum(axis=1), valid.sum(axis=1)], axis=1)
    tau = []
    for total, square, n in moments.sum(axis=0)-moments:
        count = n.clip(min=1)
        mean = total/count
        se = np.sqrt((square/count-mean**2).clip(min=0)/count)
        tau.append(cooling(np.stack([mean, se, n], axis=1))[0])
    return np.array(tau)


def jackknife(estimates):
    return np.sqrt(len(estimates)-1)*np.std(estimates)


def main(source, output):
    rows = []
    with np.load(output/"local.npz") as data:
        traces = data["traces"]
    for i, (axis, x) in enumerate(GRID):
        for j, m in enumerate(MODELS[:3]):
            blocks = [read_batch(source, (axis, x, m, base))[1] for base in range(0, 4000, BLOCK)]
            tau, se = cooling(traces[i, j])
            loo = refits(np.array(blocks))
            err = jackknife(loo)
            rows.append((axis, x, m, tau, se, np.isfinite(loo).sum(), err, err/se, *loo))
    write_csv(output, "uncertainty.csv", "axis x model tau_us fit_SE supported jackknife_SE ratio "+
              " ".join(f"omit_{i:02}" for i in range(20)), rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batches", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    main(args.batches, args.output)
