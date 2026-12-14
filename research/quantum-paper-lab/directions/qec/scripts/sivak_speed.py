"""Two seeded repeats of the P=30 pilot protocol for Fig. 5c."""
import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from functools import partial
from pathlib import Path

import numpy as np

from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import BATCH, train
from sivak_threshold import ArityMemory, OUTPUT, WINDOW, WINDOW_SHOTS, sampler

RESULT = DATA.parent/'rl-qec-speed-20261214'
LATE = range(210, 291, 10)
EXTENDED = range(210, 341, 10)


def base_seed(rep, d):
    return 100_000_000*rep + 1_000_000*d + 900_000


class Repeat(ArityMemory):
    """Keep the original noise instance. Never replay another policy's observations."""
    def __init__(self, d, p, folder, key, **kwargs):
        super().__init__(d, p, folder, **kwargs)
        self.key = key
        if self.cache and int(self.cache[-1]['seed']) != key+29_999:
            raise ValueError('Checkpoint belongs to another random stream')

    def initial_baseline(self, agent):
        z = self.perturbations(self.key+30_000, len(agent.mu))
        baseline = self.batch_rewards(agent.mu+agent.std*z, self.key+31_000).mean(0)
        np.save(self.path/'baseline.npy', baseline)
        return baseline

    def measure(self, rates, epoch, seed):
        # The checkpoint history indexes snapshots only. Counts go in window/.
        tmp = self.path/'rates.tmp.npy'
        np.save(tmp, rates)
        tmp.replace(self.path/f'rates_{epoch}.npy')
        return dict(d=self.d, P=self.p, epoch=epoch, seed=seed)


def run(job, root=None, *, memory=Repeat):
    rep, d = job
    folder = (root or RESULT)/f'r{rep}'
    key = base_seed(rep, d)
    path = folder/f'P30_d{d}'
    if (path/'completed.csv').exists():
        if read(path, 'completed').seed != key:
            raise ValueError('Completed run has a different seed')
        return
    workers = {15: 3, 13: 2}.get(d, 1)
    with (ProcessPoolExecutor(workers) if workers > 1 else nullcontext()) as pool:
        cls = partial(memory, folder=folder, key=key, pool=pool, workers=workers)
        train((folder, d, 30), cls, checkpoint=True, key=key)


def late_shots(d, t):
    return {9: 2**18, 11: 2**20, 13: 2**22, 15: 2**(23 if t <= 230 else 24)}.get(d, 2**17)


def reuse_late(rep, d, t):
    return d <= 7 and (rep == 0 or t in WINDOW)


def evaluate(job, root=None, late=False, *, late_offset=40_000, window_offset=25_000):
    rep, d, t = job
    folder = (root or RESULT)/f'r{rep}'
    path = folder/('late' if late else 'window')/f'd{d}_{t}.csv'
    seed = base_seed(rep, d)+(late_offset if late else window_offset)+t
    shots = late_shots(d, t) if late else WINDOW_SHOTS.get(d, 2**17)
    if path.exists():
        old = read(path.parent, path.stem)
        if (old.d, old.P, old.epoch, old.seed, old.shots) != (d, 30, t, seed, shots):
            raise ValueError(f'Incompatible cached evaluation {path}')
        return
    source = folder if rep else OUTPUT/'pilot'
    rates = np.load(source/f'P30_d{d}'/f'rates_{t}.npy')
    row = sampler(d).measure(rates, t, seed, shots=shots)
    tmp = path.with_suffix('.tmp')
    write_csv(tmp, [row])
    tmp.replace(path)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workers', type=int, default=9)
    ap.add_argument('--output', type=Path, default=RESULT)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--late', action='store_true', help='Decode frozen policies only, no training')
    mode.add_argument('--extend', action='store_true', help='Extend frozen-policy decoding through epoch 340')
    args = ap.parse_args()
    if args.late or args.extend:
        epochs = EXTENDED if args.extend else LATE
        jobs = [(r, d, t) for d in reversed(DISTANCES) for t in reversed(epochs)
                for r in range(3) if not reuse_late(r, d, t)]
        for repeat in range(3):
            (args.output/f'r{repeat}'/'late').mkdir(exist_ok=True, parents=True)
        with ProcessPoolExecutor(args.workers) as pool:
            list(pool.map(partial(evaluate, root=args.output, late=True), jobs))
        raise SystemExit
    for repeat in (1, 2):
        (args.output/f'r{repeat}'/'window').mkdir(exist_ok=True, parents=True)
    jobs = [(r, d) for d in reversed(DISTANCES) for r in (1, 2)]
    with ProcessPoolExecutor(args.workers) as pool:
        trainings = [pool.submit(run, job, args.output) for job in jobs]
        measurements = []
        # Submit the largest decoder jobs as soon as their snapshots are saved.
        pending = [(r, d, t) for r, d in jobs for t in WINDOW]
        while pending:
            for future in trainings:
                if future.done():
                    future.result()
            for r, d, t in pending.copy():
                index = args.output/f'r{r}'/f'P30_d{d}'/'evaluation.csv'
                if index.exists() and f'\n{d},30,{t},' in index.read_text():
                    measurements.append(pool.submit(evaluate, (r, d, t), args.output))
                    pending.remove((r, d, t))
                elif (index.parent/'completed.csv').exists():
                    raise ValueError(f'Missing snapshot at epoch {t} in {index}')
            if pending:
                time.sleep(3)
        for future in trainings + measurements:
            future.result()
