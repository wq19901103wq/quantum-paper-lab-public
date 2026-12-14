"""Transfer qec-rl-lab's two irreducible rates to the existing Fig. 5b or S8 circuits."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import Memory
from sivak_stim import dependencies, odd_probabilities

STATIC = DATA.parent / 'rl-qec-static-20261213'


def optimal_events():
    """Expected events per epoch for a perfectly tracked optimum, with no sampling."""
    circuit, noise, model = dependencies()
    reference = json.loads((DATA.parent/'rl-qec-github-20261213/archive.json').read_text())
    target = reference['million_events_per_epoch']['optimal']['paper']
    per_epoch = reference['cycles'] // 1000
    low, high = reference['memory']['base']
    floors = dict(github=np.repeat([low, high], [17, 24]),
                  s8_calibrated=model.DriftingError(distance=3, seed=10).irreducible_error)
    rows = []
    for rounds in (3, 10):
        for basis in ('X', 'Z'):
            ideal = circuit.surface_code_XZZX(3, rounds, basis)
            if ideal.num_detectors != 8*rounds or per_epoch % rounds:
                raise ValueError('Unexpected detector budget')
            for name, rates in floors.items():
                probs = odd_probabilities(noise.add_learnable_noise(3, ideal, rates))
                events = probs.sum() * (per_epoch // rounds) / 1e6
                rows.append(dict(rounds=rounds, basis=basis, floor=name, edr=probs.mean(),
                                 million=events, paper_million=target, delta_million=events-target))
    return rows


def mechanisms(env, rates, signatures=False):
    dem = env.noisy(rates).detector_error_model().flattened()
    if signatures:
        # After expanding REPEAT, distinct records can flip the same detectors.
        return [(tuple(i.targets_copy()), i.args_copy()[0]) for i in dem if i.type == 'error']
    return np.mean([i.args_copy()[0] for i in dem if i.type == 'error'])


def match(env, base, direction, target):
    # Never evaluate the all-zero circuit: zero-probability mechanisms disappear.
    def residual(scale):
        return mechanisms(env, base + scale*direction) - target
    factor = brentq(residual, 1e-4, 3, xtol=1e-9)
    return base + factor*direction, factor


def check_order(env, floor, start):
    low = mechanisms(env, floor, True)
    high = mechanisms(env, start, True)
    if len(low) != len(high) or any(k != j or p > q+1e-14
                                    for (k, p), (j, q) in zip(low, high)):
        raise ValueError('DEM support or probability order changed')
    return len(low)


def compare(d, replay=None):
    env = Memory(d, 30)
    key = 1_000_000*d + 30_000*30
    initial = np.random.default_rng(key).uniform(-2, 2, env.model.n_params)
    base = env.model.irreducible_error
    excess = env.model.get_error(0, initial) - base
    old = read(STATIC/f'P30_d{d}', 'evaluation')
    paper = read(DATA, 'fig5b')
    first, last = [paper[(paper.d == d) & (paper.epoch == e)][0] for e in (0, 500)]
    split = np.where(np.arange(env.n) < 2*d*d-1, .001, .002)
    uniform = np.full_like(split, .001)
    zero = np.zeros_like(split)
    same, same_factor = match(env, zero, uniform, mechanisms(env, split))
    rows = []

    def point(label, floor, epoch, factor=1., extra=None):
        start = floor + (excess if extra is None else extra)
        rates = floor if epoch == -1 else start
        count = check_order(env, floor, start)
        if replay is not None:
            record, = replay[(replay.d == d) & (replay.case == label) & (replay.epoch == epoch)]
            x = mechanisms(env, rates)
            if abs(x-record.physical) > 1e-13:
                raise ValueError('Saved x changed')
            rows.append(dict(d=d, case=label, epoch=epoch, old_unique=record.mechanisms,
                             instructions=count, delta_x=x-record.physical))
            return
        if label == 'original':
            record = old[old.epoch == epoch][0]
            if not np.isclose(mechanisms(env, rates), record.physical, rtol=1e-12, atol=0):
                raise ValueError('Original setup changed')
            row = dict(zip(old.dtype.names, record))
        else:
            row = env.measure(rates, epoch, 50_000_000+key+len(rows))
        x, ref = ((last.physical, first.floor) if epoch == -1 else (first.physical, first.ler))
        dx, dl = row['physical']/x-1, row['ler']/ref-1
        rows.append(dict(case=label, **row, paper_ler=ref, relative_L=dl,
                         x_reference='epoch500_ceiling' if epoch == -1 else 'epoch0',
                         paper_x=x, relative_x=dx, factor=factor,
                         comparable=int(row['failures'] >= 25),
                         mechanisms=count))

    for label, floor, factor in [('original', base, 1.), ('github', split, 1.),
                                 ('uniform_same_floor_x', same, same_factor)]:
        if d <= 7:
            point(label, floor, -1, factor)
        point(label, floor, 0, factor)
    for label, floor in [('original', base), ('github', split)]:
        rates, factor = match(env, floor, excess, first.physical)
        point(label+'_start_x', floor, 0, factor, rates-floor)
    if d <= 7:
        for label, floor in [('github', split), ('uniform', uniform)]:
            rates, factor = match(env, zero, floor, last.physical)
            point(label+'_ceiling', rates, -1, factor)
    print('d', d, 'done', flush=True)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--s8-only', action='store_true', help='Only compute ideal S8 event counts')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.s8_only:
        write_csv(args.output/'s8_floor.csv', optimal_events())
        raise SystemExit
    with ProcessPoolExecutor(args.workers) as pool:
        results = []
        for batch in pool.map(compare, DISTANCES):
            results.extend(batch)
            write_csv(args.output/'floor.csv', results)
