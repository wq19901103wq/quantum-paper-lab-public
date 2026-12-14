"""Remeasure shared ideal controls and high-leverage epochs on frozen policies."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from sivak_matched import OUTPUT as MATCHED
from sivak_precision import measure, snapshot
from sivak_seeds import OUTPUT as SEEDS
from sivak_seeds_analysis import RUNS

OUTPUT = MATCHED.parent/'rl-qec-endpoints-20261214'
ENDPOINTS = (210, 220, 330, 340)
SHOTS = {15: 2**24, 13: 2**22}


def plan():
    for d, shots in SHOTS.items():
        seed = 700_000_000+100_000*d
        for j in range(16):
            yield (d, 0, -1, seed+j, shots), snapshot(d, 0, -1)
        for i, (group, key) in enumerate(RUNS, 1):
            for t in ENDPOINTS:
                if int(key) <= 2:
                    path = snapshot(d, int(key)+2*(group == 'B'), t)
                else:
                    path = SEEDS/group/f'r{key}'/f'P30_d{d}'/f'rates_{t}.npy'
                yield (d, i, t, seed+10_000*i+t, shots//4), path


def simulate(workers, output=OUTPUT):
    jobs = list(plan())
    for job, path in jobs:
        if not path.is_file():
            raise FileNotFoundError(path)
    folder = output/'blocks'
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        tasks = [pool.submit(measure, job, folder, path) for job, path in jobs]
        for i, task in enumerate(as_completed(tasks), 1):
            task.result()
            if i % 4 == 0:
                print(f'{i}/{len(tasks)} blocks ready', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=10)
    parser.add_argument('--output', type=Path, default=OUTPUT,
                        help='Read and write cached measurements under OUTPUT/blocks')
    args = parser.parse_args(argv)
    simulate(args.workers, args.output)


if __name__ == '__main__':
    main()
