"""Complete the four-key triplet and independently extend each ideal reference."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

from sivak_precision import measure
from sivak_seeds import OUTPUT as SEEDS, REPEATS, Paired, plan, train_pair
from sivak_size_analysis import verify_rates
from sivak_speed import late_shots

OUTPUT = SEEDS.parent/'rl-qec-matched-20261214'
BLOCKS = {11: 36, 13: 12, 15: 12}
DISTANCES = tuple(BLOCKS)
NEW = (11,)


class Matched(Paired):
    original_root = OUTPUT/'A'


def ideal_plan():
    for d in reversed(DISTANCES):
        for j in range(BLOCKS[d]):
            yield d, 0, -1, 600_000_000+100_000*d+j, late_shots(d, 340)


def simulate(workers):
    folder = OUTPUT/'blocks'
    folder.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(workers) as pool:
        training = [pool.submit(train_pair, (r, 11), OUTPUT, Matched) for r in REPEATS]
        tasks = [pool.submit(measure, job, folder) for job in ideal_plan()]
        for task in training:
            task.result()
        for group, seed in [('A', 100), ('B', 200)]:
            verify_rates(OUTPUT/group, seed, NEW, REPEATS)
        tasks.extend(pool.submit(measure, job, folder, path) for job, path in plan(NEW, OUTPUT))
        for i, task in enumerate(as_completed(tasks), 1):
            task.result()
            if i % 4 == 0:
                print(f'{i}/{len(tasks)} blocks ready', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=10)
    simulate(parser.parse_args().workers)
