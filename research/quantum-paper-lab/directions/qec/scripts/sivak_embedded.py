"""Project a full d=15 policy's random draws onto translated d=13 channels."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from sivak_precision import measure
from sivak_regions import mapping
from sivak_scaling import read
from sivak_seeds import OUTPUT as SEEDS
from sivak_seeds_analysis import RUNS
from sivak_size import SIZE
from sivak_speed import EXTENDED, RESULT, Repeat, base_seed
from sivak_static import train

OUT = RESULT.parent/'rl-qec-embedded-20261214'


def source(run):
    g, r = run
    root = (RESULT if g == 'A' else SIZE) if int(r) <= 2 else SEEDS/g
    return root/f'r{r}'/'P30_d15'


def target(run, root=OUT):
    return root/run/'P30_d13'


def measurement(run, t):
    return 13, int(run[1]), t, 920_000_000 + RUNS.index(run)*1000 + t, 2**22


class Embedded(Repeat):
    def __init__(self, d, p, *, run, key, root=OUT):
        super().__init__(d, p, root/run, key)
        self.ix = mapping()
        if (d, p) != (13, 30) or len(np.unique(self.ix)) != self.n or min(self.ix) < 0:
            raise ValueError('Incomplete physical embedding')
        parent = type(self.model)(15, P=p, seed=115 if run[0] == 'A' else 215, mean_omega=.004/p)
        self.width = parent.n_params
        self.model.omega[:] = parent.omega[self.ix] * self.previous[0].extra_factor
        # The parent RNG streams have fixed widths, including gates outside the patch.
        self.flat = (self.ix[:, None]*p + np.arange(p)).ravel()
        for t, rates in [(-1, self.model.irreducible_error),
                         (0, self.model.get_error(0, self.initial_controls(key)))]:
            if not np.array_equal(rates, np.load(source(run)/f'rates_{t}.npy')[self.ix]):
                raise ValueError(f'Incompatible parent field {run}, epoch {t}')
            local = self.path/f'rates_{t}.npy'
            if local.exists() and not np.array_equal(rates, np.load(local)):
                raise ValueError(f'Incompatible projected checkpoint {local}')

    def initial_controls(self, key):
        return np.random.default_rng(key).uniform(-2, 2, self.width)[self.flat]

    def perturbations(self, seed, width):
        if width != len(self.flat):
            raise ValueError('Unexpected projected policy width')
        z = super().perturbations(seed, self.width)
        return z[:, self.flat].copy()


def train_one(run, *, root):
    key = base_seed(int(run[1]), 15)
    folder = root/run
    folder.mkdir(exist_ok=True)
    cls = partial(Embedded, run=run, key=key, root=root)
    if (target(run, root)/'completed.csv').exists():
        if read(target(run, root), 'completed').seed != key:
            raise ValueError('Wrong training key')
        return
    train((folder, 13, 30), cls, checkpoint=True, key=key)


def decode_one(item, *, root):
    run, t = item
    measure(measurement(run, t), root/'blocks', target(run, root)/f'rates_{t}.npy')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=8)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    (args.output/'blocks').mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(partial(train_one, root=args.output), RUNS))
        jobs = [(run, t) for t in EXTENDED for run in RUNS]
        for i, _ in enumerate(pool.map(partial(decode_one, root=args.output), jobs), 1):
            if i % 8 == 0:
                print(f'{i}/{len(jobs)} blocks', flush=True)
