"""Fig. 5b: test shared gate noise floors across paired controls and sensitivities."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import beta, binomtest

from sivak_bound import parity
from sivak_channel import SHOTS
from sivak_joint import setup
from sivak_paired import records
from sivak_readout import transform
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_shared import multiplicities
from sivak_static import interval

SOURCE = DATA.parent/'rl-qec-paired-20261213'
RUNS = 256
METHODS = ('parity', 'any', 'linear')


def draw(env, r):
    if r == 0:
        control, model = 1000000*env.d+900000, 100+env.d
    else:
        control = 64000000+100*r+env.d
        model = 65000000+100*r+env.d
    params = type(env.model)(env.d, P=env.p, seed=model, mean_omega=.004/env.p)
    p = np.random.default_rng(control).uniform(-2, 2, params.n_params)
    return params.get_error(0, p)-params.irreducible_error, control, model


def baseline(env, row):
    return np.where(np.arange(env.n) < 2*env.d**2-1, row.a, row.b)


def axis(env):
    """Compress identical powers per channel. A channel never mixes gate arities."""
    tagged, example, i, j = multiplicities(env, 'channel')
    channels = np.array([int(r[0]) for r in example])
    idx, n = np.unique(np.stack([channels, i, j]), axis=1, return_counts=True)
    ch, left, right = idx

    def mean(rates):
        p = rates[ch]
        return (parity(p, p, left, right) @ n)/len(example)

    return tagged, mean


def spans(job):
    d, floors = job
    env, old, first, last = setup(d)
    tagged, mean = axis(env)
    rows = []
    for r in range(RUNS+1):
        extra, control, model = draw(env, r)
        if r == 0 and not np.array_equal(extra, old):
            raise ValueError('Original instance changed')
        for row in floors:
            base = baseline(env, row)
            if mean(base) > last.physical+1e-13 or min(extra) <= 0:
                raise ValueError('Check ideal x and monotonicity')
            low, high = [brentq(lambda m: mean(base+m*extra)-t*first.physical, 0., 4.,
                                xtol=1e-14) for t in (.95, 1.05)]
            err = ''
            if r <= 1:
                rates = base+low*extra
                actual = np.mean([p for _, _, p in records(tagged.noisy(rates))])
                err = abs(actual-.95*first.physical)
                if err >= 1e-12:
                    raise ValueError('Wrong DEM average')
            rows.append(dict(source=row.source, run=r, d=d, control=control, model=model,
                             x_ideal=mean(base), x500=last.physical, x0=first.physical,
                             low=low, high=high, stim_error=err))
    print('axis', d, flush=True)
    return rows


def estimates(k, n, ref):
    if k < 25 or 2*k >= n:
        raise ValueError('Check sample size and parity inversion')
    f = k/n
    fields = dict(shots=n, failures=k, f=f, paper_L=ref)
    for method in METHODS:
        ler = transform(f, method, True)
        fields[method] = ler
        fields['rel_'+method] = ler/ref-1
    return fields


def ideal(floors):
    old = read(SOURCE, 'joint')
    rows = []
    for d in (3, 5, 7):
        env, _, first, _ = setup(d)
        for row in floors:
            reuse = row.source == 'saved' or d == 3
            if d == 3:
                point = row
            elif reuse:
                point, = old[(old.mode == 'channel') & (old.d == d) & (old.epoch == -1)]
            else:
                point = env.measure(baseline(env, row), -1, 66000000+d)
            lo, hi = interval(point['failures'], point['shots'])
            rows.append(dict(source=row.source, d=d, a=row.a, b=row.b, reused=int(reuse),
                             seed=point['seed'], lo=lo, hi=hi,
                             **estimates(point['failures'], point['shots'], first.floor)))
    return rows


def select(spans, floors):
    jobs, summary = [], []
    for i, row in enumerate(floors):
        group = spans[spans.source == row.source]
        for r in range(RUNS+1):
            t = group[group.run == r]
            low, high = max(t.low), min(t.high)
            if sorted(t.d) != list(DISTANCES):
                raise ValueError('Incomplete distances')
            summary.append(dict(source=row.source, run=r, low=low, high=high, ok=int(low <= high),
                                lower_d=t.d[t.low.argmax()], upper_d=t.d[t.high.argmin()]))
            if r == 0:
                continue
            choices = [('edge', t.low[t.d == 7].item())]
            if low <= high:
                choices.append(('common', (low+high)/2))
            for j, (name, m) in enumerate(choices):
                base = 70000000 if row.source == 'probe' else 67000000+10000*i
                jobs.append((row, r, name, m, base+1000*j+r))
    return jobs, summary


def sample(jobs):
    env, _, first, _ = setup(7)
    _, mean = axis(env)
    rows = []
    for row, r, name, m, seed in jobs:
        rates = baseline(env, row)+m*draw(env, r)[0]
        sampler = env.noisy(rates).compile_detector_sampler(seed=seed)
        det, obs = sampler.sample(SHOTS, separate_observables=True, bit_packed=True)
        pred = env.decoder.decode_batch(det, bit_packed_shots=True)
        if obs.shape != pred.shape or obs.shape != (SHOTS, 1):
            raise ValueError('Expected one observable')
        k = np.count_nonzero(pred != obs)
        rows.append(dict(source=row.source, run=r, choice=name, m=m, seed=seed,
                         x=mean(rates), paper_x=first.physical, **estimates(k, SHOTS, first.ler)))
    return rows


def run(out, workers, probe=False):
    out.mkdir(exist_ok=True, parents=True)
    if probe:
        point = read(out, 'ideal_probe')[0]
        floors = np.rec.fromrecords([('probe', point.a, point.b)], names='source,a,b')
        prefix = 'probe'
    else:
        table = read(SOURCE, 'shared_direct')
        floors = table[table.mode == 'channel']
        prefix = 'instances'
    with ProcessPoolExecutor(workers) as pool:
        if not probe:
            task = pool.submit(ideal, floors)
        groups = pool.map(spans, [(d, floors) for d in DISTANCES])
        write_csv(out/f'{prefix}_axes.csv', [r for g in groups for r in g])
        jobs, summary = select(read(out, prefix+'_axes'), floors)
        write_csv(out/f'{prefix}_ranges.csv', summary)
        for row in floors:
            hits = sum(r['ok'] for r in summary if r['run'] and r['source'] == row.source)
            print(row.source, hits, RUNS, binomtest(hits, RUNS).proportion_ci(), flush=True)
        if not probe:
            write_csv(out/'instances_ideal.csv', task.result())
        groups = pool.map(sample, [jobs[i::workers] for i in range(workers)])
        rows = sorted([r for g in groups for r in g], key=lambda r: r['seed'])
    for row in rows:
        k = row['failures']
        row['f_lower'] = beta.ppf(.01/len(rows), k, SHOTS-k+1)
    write_csv(out/f'{prefix}_start.csv', rows)
    print(len(rows), 'starts, lowest simultaneous bound', min(r['f_lower'] for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--probe', action='store_true', help='Only check the selected ideal_probe floor')
    args = parser.parse_args()
    run(args.out, args.workers, args.probe)
