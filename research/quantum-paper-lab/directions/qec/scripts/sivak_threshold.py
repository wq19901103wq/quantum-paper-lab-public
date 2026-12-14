"""Train the previously measured arity setting. DEM labels never enter the sampler."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from pathlib import Path

import numpy as np

from sivak_floor import mechanisms
from sivak_joint import pattern
from sivak_paired import tagged
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import Memory, train

PAIRED = DATA.parent/'rl-qec-paired-20261213'
OUTPUT = DATA.parent/'rl-qec-threshold-20261214'
EXTRA = {13: 3, 15: 8}
WINDOW_SHOTS = {9: 2**17, 11: 2**18, 13: 2**20, 15: 2**21}
WINDOW = range(100, 221, 10)


@lru_cache(maxsize=1)
def sampler(d):
    return Memory(d, 30)


def sample_chunk(job):
    d, rates, seed = job
    env = sampler(d)
    return [env.observe(r, seed+j) for j, r in enumerate(rates)]


class ArityMemory(Memory):
    def __init__(self, d, p, folder, pool=None, workers=1):
        super().__init__(d, p)
        self.path = folder/f'P{p}_d{d}'
        self.cache = {}
        for file in ('pre_restart.csv', 'evaluation.csv'):
            if (self.path/file).exists():
                with (self.path/file).open() as f:
                    self.cache.update({int(row['epoch']): row for row in csv.DictReader(f)})
        self.pool, self.workers = pool, workers
        old = read(PAIRED, 'joint')
        rows = old[(old.mode == 'arity') & (old.P == p)]
        if (p != 30 or len(rows) != 10 or not np.all(rows.a == rows[0].a)
                or not np.all(rows.b == 2*rows.a)
                or not np.all(rows.extra_factor == rows[0].extra_factor)):
            raise ValueError('Expected the same arity calibration at every distance')
        self.previous = {int(r.epoch): r for r in rows if r.d == d}
        self.model.irreducible_error[:] = rows[0].a * (pattern(self, 2)/.001)
        self.model.omega *= rows[0].extra_factor
        self.labelled = tagged(self, 'arity')

    def batch_rewards(self, candidates, offset):
        if self.pool is None:
            return super().batch_rewards(candidates, offset)
        jobs = []
        for chunk in np.array_split(candidates, self.workers):
            jobs.append((self.d, [self.model.get_error(0, a) for a in chunk], offset))
            offset += len(chunk)
        return np.concatenate(list(self.pool.map(sample_chunk, jobs)))

    def measure(self, rates, epoch, seed):
        if epoch in self.cache:
            row = self.cache[epoch]
            if (not np.array_equal(rates, np.load(self.path/f'rates_{epoch}.npy'))
                    or int(row['seed']) != (self.previous[epoch].seed if epoch in self.previous else seed)):
                raise ValueError(f'Interrupted run differs at d={self.d}, epoch={epoch}')
            return row
        x = mechanisms(self.labelled, rates)
        if epoch in self.previous:
            old = self.previous[epoch]
            plain = mechanisms(self, rates)
            if max(abs(x-old.physical), abs(plain-old.plain_x)) > 1e-13:
                raise ValueError('Incompatible rates for replay')
            row = {k: old[k] for k in
                   ('d','P','epoch','seed','physical','shots','failures','ler','lo','hi')}
        else:
            row = super().measure(rates, epoch, seed)
            plain = row['physical']
        np.save(self.path/f'rates_{epoch}.npy', rates)
        return dict(row, physical=x, plain_x=plain, reused=int(epoch in self.previous))


class PilotMemory(ArityMemory):
    """Same physical instance, with an independent pilot estimate of local rewards."""
    def __init__(self, d, p, folder, **kwargs):
        super().__init__(d, p, folder, **kwargs)
        original = read(folder.parent/self.path.name, 'evaluation')
        if not np.array_equal(original.epoch[:2], [-1, 0]):
            raise ValueError('Missing original controls')
        self.previous = {int(r.epoch): r for r in original[:2]}

    def initial_baseline(self, agent):
        z = np.random.default_rng(80_000_000+10_000*self.d).standard_normal((40, len(agent.mu)))
        rewards = self.batch_rewards(agent.mu + agent.std*z, 81_000_000+10_000*self.d)
        baseline = rewards.mean(0)
        np.save(self.path/'baseline.npy', baseline)
        return baseline


def run(job, pilot=False):
    folder, d, p = job
    memory = PilotMemory if pilot else ArityMemory
    workers = {15: 4, 13: 3, 11: 2}.get(d, 1)
    if workers == 1:
        train(job, partial(memory, folder=folder), checkpoint=True)
    else:
        with ProcessPoolExecutor(workers) as pool:
            train(job, partial(memory, folder=folder, pool=pool, workers=workers), checkpoint=True)


def extra_block(job):
    folder, d, j, final = job
    kind, epoch, offset = ('final', 500, 73_000_000) if final else ('floor', -1, 72_000_000)
    path = folder/f'{kind}_d{d}_{j}.csv'
    if path.exists():
        return
    path_d = folder/f'P30_d{d}'
    if final and not (path_d/'completed.csv').exists():
        raise ValueError(f'Pilot training is incomplete for d={d}')
    rates = np.load(path_d/f'rates_{epoch}.npy')
    row = sampler(d).measure(rates, epoch, offset+100*d+j)
    tmp = path.with_suffix('.tmp')
    write_csv(tmp, [row])
    tmp.replace(path)
    print(path.name, row['failures'], flush=True)


def measure_window(job):
    folder, d, epoch = job
    path = folder/'window'/f'd{d}_{epoch}.csv'
    if path.exists():
        return
    rates = np.load(folder/f'P30_d{d}'/f'rates_{epoch}.npy')
    row = sampler(d).measure(rates, epoch, 74_000_000+10_000*d+epoch, shots=WINDOW_SHOTS[d])
    tmp = path.with_suffix('.tmp')
    write_csv(tmp, [row])
    tmp.replace(path)
    print(path.name, row['failures'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--distances', type=int, nargs='+', choices=DISTANCES, default=DISTANCES)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--extra-floors', action='store_true')
    mode.add_argument('--pilot-finals', action='store_true', help='Re-evaluate pilot endpoints only')
    mode.add_argument('--pilot-window', action='store_true', help='Independent pilot speed measurements')
    mode.add_argument('--pilot', action='store_true', help='Write paired training under output/pilot')
    args = parser.parse_args()
    if args.pilot or args.pilot_finals or args.pilot_window:
        args.output = args.output/'pilot'
    args.output.mkdir(exist_ok=True, parents=True)
    if args.pilot_window:
        (args.output/'window').mkdir(exist_ok=True)
        with ProcessPoolExecutor(3) as processes:
            list(processes.map(measure_window, [(args.output, d, t) for d in WINDOW_SHOTS
                    if d in args.distances for t in WINDOW]))
    elif args.extra_floors or args.pilot_finals:
        with ProcessPoolExecutor(2) as processes:
            list(processes.map(extra_block, [(args.output, d, j, args.pilot_finals)
                    for d, n in EXTRA.items() if d in args.distances for j in range(n)]))
    else:
        jobs = [(args.output, d, 30) for d in sorted(set(args.distances), reverse=True)]
        with ProcessPoolExecutor(len(jobs)) as processes:
            list(processes.map(partial(run, pilot=args.pilot), jobs))
