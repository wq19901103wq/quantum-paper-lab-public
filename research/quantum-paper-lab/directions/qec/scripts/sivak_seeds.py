"""Two additional training keys per distance, crossed with the same two Ω draws."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

from sivak_precision import EPOCHS as DOUBLE, OUTPUT as PRECISION, measure
from sivak_size import Resampled
from sivak_size_analysis import verify_rates
from sivak_speed import EXTENDED, Repeat, base_seed, late_shots, run

OUTPUT = PRECISION.parent/'rl-qec-seeds-20261214'
DISTANCES = (13, 15)
REPEATS = (3, 4)


class Paired(Resampled):
    original_root = OUTPUT/'A'


def train_pair(job, output=OUTPUT, paired=Paired):
    for group, cls in [('A', Repeat), ('B', paired)]:
        root = output/group
        (root/f'r{job[0]}').mkdir(parents=True, exist_ok=True)
        run(job, root, memory=cls)
        print(group, job, 'trained', flush=True)


def plan(distances=DISTANCES, output=OUTPUT):
    for d in reversed(distances):
        for t in EXTENDED:
            shots = late_shots(d, t)*(1 + (t in DOUBLE))
            for group, offset in [('A', 40_000), ('B', 50_000)]:
                for r in REPEATS:
                    path = output/group/f'r{r}'/f'P30_d{d}'/f'rates_{t}.npy'
                    yield (d, r, t, base_seed(r, d)+offset+t, shots), path


def simulate(workers):
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(train_pair, [(r, d) for d in reversed(DISTANCES) for r in REPEATS]))
    for group, seed in [('A', 100), ('B', 200)]:
        verify_rates(OUTPUT/group, seed, DISTANCES, REPEATS)
    folder = OUTPUT/'blocks'
    folder.mkdir(exist_ok=True)
    jobs = sorted(plan(), key=lambda row: row[0][-1]*row[0][0]**2, reverse=True)
    with ProcessPoolExecutor(workers) as pool:
        tasks = [pool.submit(measure, job, folder, path) for job, path in jobs]
        for i, task in enumerate(as_completed(tasks), 1):
            task.result()
            if i % 4 == 0:
                print(f'{i}/{len(tasks)} blocks ready', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=10)
    simulate(parser.parse_args().workers)
