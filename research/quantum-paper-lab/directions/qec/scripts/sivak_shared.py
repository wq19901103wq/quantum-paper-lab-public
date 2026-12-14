"""Sivak Fig. 5b: restrict d=3 ideal errors by the x limits at all distances."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import binom

from sivak_bound import envelope, parity, stratum_intervals
from sivak_joint import pattern, setup
from sivak_paired import JOINT, MODES, records, tagged
from sivak_readout import transform
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_static import per_cycle


def multiplicities(env, mode):
    """A tag cannot mix one- and two-qubit Paulis. Keep repeats in the denominator."""
    v = tagged(env, mode)
    single = 2*env.d**2-1
    example = records(v.noisy(pattern(env, 2)))

    def is_single(tag):
        if mode == 'arity':
            return tag == '1'
        return tag != 'CZ' if mode == 'gate' else int(tag) < single

    left = np.array([is_single(tag) for tag, _, _ in example])
    unit = np.where(left, np.log1p(-4*.001/3)/2, np.log1p(-16*.002/15)/8)
    powers = np.log1p(-2*np.array([p for _, _, p in example])) / unit
    if max(abs(powers-powers.round())) > 1e-8 or min(powers) < .99:
        raise ValueError('Unexpected Pauli multiplicity')
    i = np.where(left, powers.round(), 0).astype(int)
    j = np.where(left, 0, powers.round()).astype(int)
    return v, example, i, j


def coefficients(env, mode):
    v, example, i, j = multiplicities(env, mode)
    single = 2*env.d**2-1
    errors = []
    for a, b in [(.001, .002), (.01, .01), (1e-5, .01), (.01, 1e-5)]:
        items = records(v.noisy(np.where(np.arange(env.n) < single, a, b)))
        if len(items) != len(example) or any(t[:2] != u[:2] for t, u in zip(items, example)):
            raise ValueError('Record order or support changed')
        errors.append(max(abs(parity(a, b, i, j)-[p for _, _, p in items])))
    if max(errors) > 1e-12:
        raise ValueError('Failed forward DEM comparison')
    return Counter(zip(i.tolist(), j.tolist())), max(errors)


def mean_x(counts, a, b):
    return sum(n*parity(a, b, i, j) for (i, j), n in counts.items())/sum(counts.values())


def worst(mode, axes, upper, tail, edges, paper):
    lo = edges[:-1]
    ratio = np.maximum.reduce([mean_x(c, lo[:, None], lo)/limit for c, limit in axes])
    for factor in (1., 1.05):
        keep = ratio <= factor + 1e-9
        r, s = np.unravel_index(np.where(keep, upper, -1).argmax(), upper.shape)
        f = upper[r, s]+1e-12
        for method in ('parity', 'any', 'linear'):
            ler = transform(f, method, True)
            yield dict(mode=mode, factor=factor, boxes=int(keep.sum()), method=method,
                       a_lo=lo[r], a_hi=edges[r+1], b_lo=lo[s], b_hi=edges[s+1],
                       tail=tail[r, s], f_upper=f, L_upper=ler, paper_L=paper,
                       relative_upper=ler/paper-1, excluded=int(ler < .8*paper))


def compare(env, mode, axes, sizes, strata, saved, seed):
    low, high = stratum_intervals(strata)
    a = 1e-5
    limits = [brentq(lambda b: mean_x(c, a, b)-limit, 0, .01, xtol=1e-15)
              for c, limit in axes]
    b = min(limits)
    sample = env.measure(np.where(np.arange(env.n) < 17, a, b), -1, seed)
    for kind, x, y, p in [('boundary', a, b, sample), ('saved', saved.a, saved.b, saved)]:
        w = binom.pmf(strata.k, sizes[0], x)*binom.pmf(strata.l, sizes[1], y)
        tail = max(0., 1-w.sum())
        bot, top = per_cycle(w@low), per_cycle(w@high+tail)
        ratios = [mean_x(c, x, y)/limit for c, limit in axes]
        if max(ratios) > 1+1e-9:
            raise ValueError('Invalid shared floor')
        yield dict(mode=mode, source=kind, a=x, b=y, limiting_d=DISTANCES[np.argmax(ratios)],
                   max_ratio=max(ratios), seed=p['seed'], shots=p['shots'], failures=p['failures'],
                   direct=p['ler'], lo=p['lo'], hi=p['hi'], truncated=per_cycle(w@strata.p),
                   conditional_lo=bot, conditional_hi=top, tail=tail,
                   overlap=int(p['lo'] <= top and bot <= p['hi']))


def run(out, paired):
    out.mkdir(parents=True, exist_ok=True)
    axes = {mode: [] for mode in MODES}
    table = []
    for d in DISTANCES:
        env, _, _, last = setup(d)
        for mode in MODES:
            counts, error = coefficients(env, mode)
            axes[mode].append((counts, last.physical))
            table.extend(dict(mode=mode, d=d, x500=last.physical, i=i, j=j, n=n,
                              max_error=error) for (i, j), n in sorted(counts.items()))
        print('constraints', d, flush=True)
    write_csv(out/'coefficients.csv', table)
    env, _, first, _ = setup(3)
    meta = json.loads((JOINT/'bound.json').read_text())
    sizes = meta['sites']
    strata = read(JOINT, 'strata')
    edges = np.linspace(0, meta['rate_limit'], meta['cells_per_axis']+1)
    cells = (edges[:-1], edges[1:])
    _, upper, tail = envelope(sizes, strata, cells, cells)
    write_csv(out/'shared.csv', [row for mode in MODES for row in
              worst(mode, axes[mode], upper, tail, edges, first.floor)])
    joint = read(paired, 'joint')
    checks = []
    for index, mode in enumerate(MODES):
        saved, = joint[(joint.d == 3) & (joint.mode == mode) & (joint.epoch == -1)]
        checks.extend(compare(env, mode, axes[mode], sizes, strata, saved, 62000000+index))
    write_csv(out/'shared_direct.csv', checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--paired', type=Path, default=DATA.parent/'rl-qec-paired-20261213')
    args = parser.parse_args()
    run(args.out, args.paired)
