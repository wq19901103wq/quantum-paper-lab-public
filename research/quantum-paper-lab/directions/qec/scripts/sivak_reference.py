"""Repeat only the ideal reference in the four-key Fig. 5c experiment."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

from sivak_precision import measure
from sivak_seeds import DISTANCES, OUTPUT
from sivak_speed import late_shots

REFERENCE = OUTPUT/'reference'


def plan():
    for d in reversed(DISTANCES):
        for j in range(12):
            yield d, 0, -1, 500_000_000+100_000*d+j, late_shots(d, 340)


def simulate(workers):
    folder = REFERENCE/'blocks'
    folder.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(workers) as pool:
        tasks = [pool.submit(measure, job, folder) for job in plan()]
        for i, task in enumerate(as_completed(tasks), 1):
            task.result()
            print(f'{i}/{len(tasks)} blocks ready', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=8)
    simulate(parser.parse_args().workers)
