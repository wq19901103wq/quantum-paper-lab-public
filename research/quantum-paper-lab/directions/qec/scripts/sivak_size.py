"""Paired Fig. 5c runs, retaining training streams but resampling gate sensitivities."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial

import numpy as np

from sivak_scaling import DISTANCES
from sivak_speed import EXTENDED, RESULT, WINDOW, Repeat, evaluate, run

SIZE = RESULT.parent/'rl-qec-size-20261214'
OFFSET = 50_000
EARLY = WINDOW[:WINDOW.index(EXTENDED[0])]


class Resampled(Repeat):
    original_root = RESULT

    def __init__(self, d, p, folder, key, **kwargs):
        super().__init__(d, p, folder, key, **kwargs)
        original = self.original_root/folder.name/self.path.name
        start = np.random.default_rng(key).uniform(-2, 2, self.model.n_params)
        if not np.array_equal(self.model.get_error(0, start), np.load(original/'rates_0.npy')):
            raise ValueError(f'Original initial rates do not match {original}')
        new = type(self.model)(d, P=p, seed=200+d, mean_omega=.004/p)
        self.model.omega[:] = new.omega * self.previous[0].extra_factor
        for t, rates in ((-1, self.model.irreducible_error), (0, self.model.get_error(0, start))):
            path = self.path/f'rates_{t}.npy'
            if path.exists() and not np.array_equal(rates, np.load(path)):
                raise ValueError(f'Incompatible paired checkpoint {path}')


def simulate(workers):
    jobs = [(r, d) for d in reversed(DISTANCES) for r in (1, 2)]
    for r in (1, 2):
        (SIZE/f'r{r}'/'late').mkdir(exist_ok=True, parents=True)
    decode = partial(evaluate, root=SIZE, late=True, late_offset=OFFSET)
    with ProcessPoolExecutor(workers) as pool:
        trainings = {pool.submit(run, job, SIZE, memory=Resampled): job for job in jobs}
        evaluations = []
        for task in as_completed(trainings):
            task.result()
            r, d = trainings[task]
            evaluations.extend(pool.submit(decode, (r, d, t)) for t in EXTENDED)
        for task in as_completed(evaluations):
            task.result()


def decode_early(workers):
    """Use frozen B policies, stopping before the first late measurement."""
    for r in (1, 2):
        (SIZE/f'r{r}'/'window').mkdir(exist_ok=True, parents=True)
    jobs = [(r, d, t) for d in reversed(DISTANCES) for r in (1, 2) for t in EARLY]
    decode = partial(evaluate, root=SIZE, window_offset=OFFSET)
    with ProcessPoolExecutor(workers) as pool:
        list(pool.map(decode, jobs))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--early', action='store_true', help='Decode frozen B policies for epochs 100–200 only')
    args = parser.parse_args()
    (decode_early if args.early else simulate)(args.workers)
