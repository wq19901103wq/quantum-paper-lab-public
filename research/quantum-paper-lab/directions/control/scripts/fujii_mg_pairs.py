"""Paired six- and seven-qubit disorder draws for the Fig. 4c trend."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from fujii_mg import (SEED, TEST, TRAIN, V, Reservoir, boundary, closed_loop,
                      fit, hamiltonian, nmse, target)
from fujii_narma import H_DELTA


def pair(seed):
    h7, _ = hamiltonian(np.random.default_rng(seed), 7)
    # The |0> block of the least significant spin drops all XX terms containing it.
    return h7[::2, ::2] - H_DELTA*np.eye(64), h7


def simulate(i):
    y, _ = target(17)
    truth = y[TRAIN+1:]
    seed = SEED+10000+3*i
    result = dict(pair=i, seed=seed)
    trajectories = {}
    for n, h in enumerate(pair(seed), 6):
        res = Reservoir(h, 3, V)
        rho, last, w = fit(res, y[:TRAIN+1], 1e-4, seed+n-5)
        z = closed_loop(res, rho, last, w, TEST)
        trajectories[f"pair{i}_n{n}"] = z
        result[f"n{n}"] = nmse(z[1:]-truth, truth)
        result[f"projected{n}"] = boundary(z)["projections"]
    result["lower7"] = result["n7"] < result["n6"]
    result["clean"] = result["projected6"] == result["projected7"] == 0
    print(i, flush=True)
    return result, trajectories


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(args.workers) as pool:
        runs = list(pool.map(simulate, range(20)))
    rows = [r for r, _ in runs]
    paths = {k: v for _, pair_paths in runs for k, v in pair_paths.items()}
    # Row 10000 contains the final readout before feedback. It is not scored.
    np.savez_compressed(args.output/"paired_outputs.npz", **paths)
    with (args.output/"pairs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    wins = sum(r["clean"] and r["lower7"] for r in rows)
    stats = dict(pairs=len(rows), clean=sum(r["clean"] for r in rows), clean_wins=wins,
                 lower7=sum(r["lower7"] for r in rows), supported=wins >= 15,
                 median6=np.median([r["n6"] for r in rows]),
                 median7=np.median([r["n7"] for r in rows]))
    (args.output/"paired_summary.json").write_text(json.dumps(stats, indent=2)+"\n")
    print(stats)


if __name__ == "__main__":
    main()
