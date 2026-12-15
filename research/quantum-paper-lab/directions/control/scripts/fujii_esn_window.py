"""Evaluate the shorter Fig. 5 plotting windows on the Fig. 14 ESNs."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from simulate_fujii_esn import DRAWS, RADII, SIZES, evolve, inputs, network, scores, targets

# Match the two output widths without changing either regression.
# Repeated d=500 columns have zero contribution after background subtraction.
WINDOWS = {'STM': [*range(51), 500], 'PC': [*range(11), *([500]*41)]}


def draw(job):
    out, n, index = job
    path = out/f'{n}-{index}.npy'
    if path.exists():
        arr = np.load(path, allow_pickle=False)
        if arr.shape != (2,40,4) or not np.isfinite(arr).all():
            raise ValueError(path)
        return
    bits = inputs(index)
    y = targets(bits, WINDOWS)
    states = evolve(*network(n, index), bits)
    values = np.array([scores(state, y) for state in states.transpose(2,0,1)])
    temp = path.with_suffix('.partial.npy')
    np.save(temp, values[:,[0,2,4,5]].reshape(2,40,4), allow_pickle=False)
    temp.replace(path)


def simulate(folder, workers):
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [(folder, n, i) for i in range(DRAWS) for n in SIZES[::-1]]
    with ProcessPoolExecutor(workers) as pool:
        for k, _ in enumerate(pool.map(draw, jobs), 1):
            if k % 32 == 0:
                print(k, len(jobs), flush=True)
    window = np.stack([[np.load(folder/f'{n}-{i}.npy', allow_pickle=False)
                        for i in range(DRAWS)] for n in SIZES])
    np.savez_compressed(folder/'window.npz', window=window, sizes=SIZES, radii=RADII)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--outdir', required=True, type=Path)
    ap.add_argument('--workers', type=int, default=6)
    args = ap.parse_args()
    simulate(args.outdir, args.workers)
