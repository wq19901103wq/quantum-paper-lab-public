"""Post hoc Fig. 4 check. Seeds 47–146 are disjoint from the primary comparison."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np

from schuld_encoding import OUT, save, train


def summary(job):
    history, _, result = train(job)
    rmse = np.sqrt([row[4] for row in history])
    hits = np.flatnonzero(rmse <= 0.05)
    return (*job, rmse[60], rmse[200], int(hits[0]) if len(hits) else "", result[-2])


def sweep(out, workers):
    jobs = product(("main", "modern"), ("S5", "P5"), range(47, 147))
    with ProcessPoolExecutor(workers) as pool:
        data = list(pool.map(summary, jobs))
    save(out / "seeds.csv", "arm panel seed rmse60 rmse200 first_hit c5_abs", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    sweep(args.out, args.workers)
