"""Test common single-qubit and CZ floors against both Fig. 5b endpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import stim

from sivak_floor import check_order, compare, match, mechanisms
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import CYCLES, Memory
from sivak_stim import dependencies

RATIOS = (1, 2, 10)
ARCHIVE = DATA.parent/'rl-qec-github-20261213'


class Background(Memory):
    """SI1000 at strength p, replacing only active gate rates by the controlled rates."""
    def __init__(self, d, controls):
        super().__init__(d, controls)
        circuit, noise, _ = dependencies()
        self.ideal = circuit.surface_code_XZZX(d, CYCLES, 'X')
        self.pairs = noise.order_qubit_pairs(d)
        self.si1000 = noise.add_si1000_noise
        if self.noisy(pattern(self, 10)*.1) != self.si1000(self.ideal, .001):
            raise ValueError('Inconsistent SI1000 floor')

    def noisy(self, rates):
        if len(rates) == self.n:  # Memory's original template check
            return super().noisy(rates)
        p = rates[-1]

        def replace(c):
            result = stim.Circuit()
            active = None
            for op in c:
                if isinstance(op, stim.CircuitRepeatBlock):
                    result.append(stim.CircuitRepeatBlock(op.repeat_count, replace(op.body_copy())))
                elif active is None:
                    result.append(op)
                    if op.name in ('H', 'X', 'Y', 'Z', 'CZ'):
                        active = op
                else:
                    # Stim can coalesce a p/10 gate error with p/10 idles in one instruction.
                    size = 2 if active.name == 'CZ' else 1
                    targets, gates = op.targets_copy(), active.targets_copy()
                    if op.name != f'DEPOLARIZE{size}' or targets[:len(gates)] != gates:
                        raise ValueError('Unexpected SI1000 gate sequence')
                    for i in range(0, len(gates), size):
                        site = tuple(t.value for t in gates[i:i+size])
                        idx = site[0] if size == 1 else self.pairs[site]
                        result.append(op.name, site, rates[idx])
                    if len(targets) > len(gates):
                        result.append(op.name, targets[len(gates):], op.gate_args_copy())
                    active = None
            if active is not None:
                raise ValueError('Missing SI1000 channel')
            return result
        return replace(self.si1000(self.ideal, p))


def setup(d, background=False):
    env = (Background if background else Memory)(d, 30)
    initial = np.random.default_rng(1_000_000*d+900_000).uniform(-2, 2, env.model.n_params)
    extra = env.model.get_error(0, initial) - env.model.irreducible_error
    if background:
        extra = np.append(extra, 0.)  # control does not change the SI1000 background
    paper = read(DATA, 'fig5b')
    first, last = [paper[(paper.d == d) & (paper.epoch == e)][0] for e in (0, 500)]
    return env, extra, first, last


def pattern(env, ratio):
    gates = .001*np.where(np.arange(env.n) < 2*env.d**2-1, 1, ratio)
    return np.append(gates, gates[-1]) if isinstance(env, Background) else gates


def ceilings(job):
    d, background, ratios = job
    env, extra, _, last = setup(d, background)
    limits = [match(env, np.zeros_like(extra), pattern(env, r), last.physical)[1] for r in ratios]
    return limits, [] if background else compare(d, replay=read(ARCHIVE, 'floor'))


def ranges(job):
    d, background, ratios, floors = job
    env, extra, first, _ = setup(d, background)
    return [[match(env, f*pattern(env, r), extra, first.physical*t)[1] for t in (.95, 1.05)]
            for r, f in zip(ratios, floors)]


def measure(job):
    d, background, ratios, floors, factors = job
    env, extra, first, last = setup(d, background)
    rows = []
    for r, f, m in zip(ratios, floors, factors):
        floor = f*pattern(env, r)
        start = floor + m*extra
        n = check_order(env, floor, start)
        x = mechanisms(env, floor)
        if x > last.physical + 1e-13:
            raise ValueError('Floor violates final x')
        for epoch in ((-1, 0) if d <= 7 else (0,)):
            ref = first.ler if epoch == 0 else first.floor
            seed = 60_000_000+int(background)*100_000+d*1000+10*r+epoch
            row = env.measure(start if epoch == 0 else floor, epoch, seed)
            rows.append(dict(ratio=r, a=floor[0], b=floor[-1], extra_factor=m,
                             instructions=n, x_floor=x, x500=last.physical, **row,
                             paper_L=ref, relative_L=row['ler']/ref-1, paper_x0=first.physical,
                             relative_x0=row['physical']/first.physical-1 if epoch == 0 else '',
                             comparable=int(row['failures'] >= 25)))
    print('measured', d, flush=True)
    return rows


def run(out, workers, background=False):
    out.mkdir(parents=True, exist_ok=True)
    ratios = (10,) if background else RATIOS
    prefix = 'si1000_' if background else ''
    jobs = [(d, background, ratios) for d in DISTANCES]
    with ProcessPoolExecutor(workers) as pool:
        limits, replay = zip(*pool.map(ceilings, jobs))
        if not background:
            write_csv(out/'replay.csv', [row for group in replay for row in group])
        floors = np.min(limits, axis=0)-1e-9
        spans = np.array(list(pool.map(ranges, [(*job, floors) for job in jobs])))
        low, high = spans[:, :, 0].max(axis=0), spans[:, :, 1].min(axis=0)
        factors = (low+high)/2
        write_csv(out/(prefix+'ranges.csv'), [dict(d=d, ratio=r, max_a=.001*limits[i][j],
                  a=.001*floors[j], low=spans[i,j,0], high=spans[i,j,1], common_low=low[j],
                  common_high=high[j], extra_factor=factors[j])
                  for i, d in enumerate(DISTANCES) for j, r in enumerate(ratios)])
        rows = []
        for group in pool.map(measure, [(*job, floors, factors) for job in jobs]):
            rows.extend(group)
            write_csv(out/(prefix+'joint.csv'), rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--background', action='store_true', help='Test physical SI1000 noise separately')
    args = parser.parse_args()
    run(args.output, args.workers, args.background)
