"""Sivak Fig. 5b: compare the ideal-control lines at d=3 and d=7 across shared floors."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta, binom

from sivak_bound import envelope, multiplicities, sample, signatures
from sivak_instances import SOURCE, axis, baseline, estimates
from sivak_joint import pattern, setup
from sivak_paired import JOINT
from sivak_readout import transform
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_shared import mean_x
from sivak_static import interval, per_cycle

MAX = 18
CELLS = 2048
BATCH = 4096


def simulate(jobs):
    env, _, _, _ = setup(7)
    circuit = env.noisy(pattern(env, 2))
    groups = signatures(circuit)
    dem = circuit.detector_error_model(flatten_loops=True)
    counts, err = multiplicities(groups, dem, .001, .002)
    stats = dict(sites=list(map(len, groups)), merged=sum(counts.values()), max_error=err)
    rows = []
    for k, l in jobs:
        seed = 68000000+100*k+l
        rng = np.random.default_rng(seed)
        exact = k+l < 2
        if exact:
            width = groups[0].shape[-1]
            data = groups[l].reshape(-1, width) if k+l else np.zeros((1, width), np.uint8)
            shots = len(data)
        else:
            shots = 2**(18-min(k, l, 2))
        failures = 0
        for _ in range(0, shots, BATCH if not exact else shots):
            if not exact:
                data = sample(groups[0], k, rng, BATCH) ^ sample(groups[1], l, rng, BATCH)
            pred = env.decoder.decode_batch(data[:, :-1].copy(), bit_packed_shots=True)
            failures += int(np.count_nonzero(pred.ravel() != data[:, -1]))
        rows.append(dict(k=k, l=l, exact=int(exact), seed=seed, failures=failures,
                         shots=shots, p=failures/shots))
    return stats, rows


def generate(out, workers):
    jobs = [(k, n-k) for n in range(MAX+1) for k in range(n+1)]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(simulate, [jobs[j::workers] for j in range(workers)]))
    stats = results[0][0]
    rows = sorted([r for _, batch in results for r in batch], key=lambda r: (r['k']+r['l'], r['k']))
    if any(s != stats for s, _ in results) or len(rows) != len(jobs):
        raise ValueError('Inconsistent fault strata')
    stats['sampled'] = sum(r['shots'] for r in rows if not r['exact'])
    write_csv(out/'ideal_strata.csv', rows)
    (out/'ideal_sites.json').write_text(json.dumps(stats, indent=2)+'\n')
    print(stats, flush=True)


def endpoints(sites, t):
    rows = read(SOURCE, 'instances_ideal')
    for r in rows[rows.d == 7]:
        w = binom.pmf(t.k, sites[0], r.a)*binom.pmf(t.l, sites[1], r.b)
        tail = max(0., 1-sum(w))
        estimate, c = w@t.p, max((w/t.shots)[t.exact == 0])
        # Two-sided Chernoff bounds for a weighted sum. Include the unsampled tail.
        u = c*np.log(40)
        lo = max(0., estimate-np.sqrt(2*estimate*u))
        hi = estimate+u+np.sqrt(u*u+2*estimate*u)+tail
        left, right = transform(r.lo, 'parity'), transform(r.hi, 'parity')
        yield dict(source=r.source, a=r.a, b=r.b, direct=r.f, direct_lo=left, direct_hi=right,
                   truncated=estimate, tail=tail, lo=lo, hi=hi, overlap=int(lo <= right and hi >= left))


def ceiling(edges, factor):
    """For channel tags every record contributes to exactly one gate class."""
    table = read(SOURCE, 'coefficients')
    lo = edges[:-1]
    keep = np.full(len(lo), len(lo))
    for d in DISTANCES:
        t = table[(table.d == d) & (table.mode == 'channel')]
        if not len(t) or (t.i*t.j).any():
            raise ValueError('Expected separate gate classes')
        counts = dict(zip(zip(t.i, t.j), t.n))
        remaining = factor*t.x500[0]+1e-12-mean_x(counts, lo, 0.)
        keep = np.minimum(keep, np.searchsorted(mean_x(counts, 0., lo), remaining, side='right'))
    return keep


def lower_limits(sites, t, edges, i, j):
    """Use per-stratum minimum weights, then a simultaneous one-sided error allowance."""
    def minimum(n):
        pmf = binom.pmf(np.arange(MAX+1)[:, None], n, edges)
        return np.minimum(pmf[:, :-1], pmf[:, 1:])

    left, right = map(minimum, sites)
    estimates, caps = np.empty(len(i)), np.empty(len(i))
    for start in range(0, len(i), BATCH):
        block = slice(start, start+BATCH)
        w = left[t.k[:, None], i[block]] * right[t.l[:, None], j[block]]
        estimates[block] = t.p@w
        caps[block] = np.max(w/t.shots[:, None], axis=0, where=t.exact[:, None] == 0,
                             initial=0.)
    margin = np.sqrt(2*estimates*caps*np.log((len(edges)-1)**2/.01))
    return estimates, np.maximum(0., estimates-margin-1e-12)


def compare(out):
    stats = json.loads((out/'ideal_sites.json').read_text())
    sizes = json.loads((JOINT/'bound.json').read_text())['sites']
    old, t = read(JOINT, 'strata'), read(out, 'ideal_strata')
    if t.p[t.exact == 1].any():
        raise ValueError('Unexpected failure with zero or one fault')
    checks = list(endpoints(stats['sites'], t))
    write_csv(out/'ideal_direct.csv', checks)
    if not all(r['overlap'] for r in checks):
        raise ValueError('Check direct vs stratified samples')
    paper = read(DATA, 'fig5b')
    d3, d7 = (paper.floor[paper.d == d][0] for d in (3, 7))
    edges = np.linspace(0., .01, CELLS+1)
    cell = edges[:-1], edges[1:]
    _, upper, _ = envelope(sizes, old, cell, cell)
    minimum = transform(.8*d3, 'parity')
    keep = ceiling(edges, 1.05)
    i, j = np.nonzero((np.arange(CELLS) < keep[:, None]) & (upper+1e-12 >= minimum))
    estimates, limits = lower_limits(stats['sites'], t, edges, i, j)
    rows = []
    strict = ceiling(edges, 1.)
    for factor in (1., 1.05):
        allowed = ceiling(edges, factor)
        selected = j < allowed[i]
        idx = np.where(selected, limits, np.inf).argmin()
        a, b = i[idx], j[idx]
        left = selected & (limits <= 12*d7)
        a_lo, b_hi = edges[i[left]], edges[j[left]+1]
        rows.append(dict(factor=factor, cells=CELLS, after_x=allowed.sum(), after_d3=selected.sum(),
                         remaining=left.sum(), paper3=d3, paper7=d7, f3_min=minimum, f7_max=12*d7,
                         a_min=a_lo.min(initial=np.inf), a_max=edges[i[left]+1].max(initial=0.),
                         b_min=edges[j[left]].min(initial=np.inf), b_max=b_hi.max(initial=0.),
                         ratio_min=(a_lo/b_hi).min(initial=np.inf), possible_b_ge_a=sum(b_hi >= a_lo),
                         worst_a=edges[a], worst_b=edges[b], step=edges[1], f3_upper=upper[a, b]+1e-12,
                         weighted=estimates[idx], f7_lower=limits[idx], L7_lower=limits[idx]/10,
                         relative=limits[idx]/(10*d7)-1))
        print(rows[-1])
    write_csv(out/'ideal_bounds.csv', rows)
    candidates = [dict(i=i[r], j=j[r], strict=int(j[r] < strict[i[r]]),
                       f3_upper=upper[i[r], j[r]]+1e-12, f7_lower=limits[r])
                  for r in np.flatnonzero(limits <= 12*d7)]
    if candidates:
        write_csv(out/'ideal_candidates.csv', candidates)


def probe(d):
    """One post-selection diagnostic. No fitting to the held-out d=5 ordinate."""
    a, b = .00233, .00001
    m = (2.036509138284673+2.0771210878075155)/2
    env, extra, first, last = setup(d)
    _, mean = axis(env)
    base = np.where(np.arange(env.n) < 2*d*d-1, a, b)
    start = base+m*extra
    rel_x = mean(start)/first.physical-1
    if abs(rel_x) > .05 or mean(base) > last.physical:
        raise ValueError('Inconsistent horizontal coordinates')
    rows = []
    for epoch in ((-1, 0) if d <= 7 else (0,)):
        first_seed = 69000000+100*d+(4 if epoch == 0 else 0)
        rates = start if epoch == 0 else base
        ref = first.ler if epoch == 0 else first.floor
        parts = [env.measure(rates, epoch, first_seed+i) for i in range(1 if epoch == 0 else 4)]
        k, n = (sum(p[key] for p in parts) for key in ('failures', 'shots'))
        lo, hi = interval(k, n)
        rows.append(dict(d=d, epoch=epoch, a=a, b=b, m=m, seed=first_seed, blocks=len(parts),
                         x_ideal=mean(base), x500=last.physical, x0=mean(start), paper_x0=first.physical,
                         rel_x0=rel_x, lo=lo, hi=hi, **estimates(k, n, ref)))
        print(d, epoch, k, n, rows[-1]['rel_parity'], flush=True)
    return rows


def repeat(job):
    point, start = job
    env, _, _, _ = setup(int(point.d))
    rates = baseline(env, point)
    rows = []
    for i in range(start, start+4):
        seed = 71000000+100*int(point.d)+i
        result = env.measure(rates, -1, seed)
        rows.append(dict(d=point.d, seed=seed, shots=result['shots'], failures=result['failures']))
    return rows


def confirm(out, workers):
    first = read(out, 'ideal_probe')
    points = first[first.epoch == -1]
    jobs = [(p, i) for p in points for i in range(0, 8 if p.d == 5 else 64, 4)]
    rows = []
    with ProcessPoolExecutor(workers) as pool:
        for batch in pool.map(repeat, jobs):
            rows.extend(batch)
            print(len(rows), 'of', 4*len(jobs), flush=True)
    write_csv(out/'ideal_repeats.csv', rows)
    results = []
    for p in points:
        k, n = (sum(r[key] for r in rows if r['d'] == p.d) for key in ('failures', 'shots'))
        alpha = .05/(2*len(points))
        lo = per_cycle(beta.ppf(alpha, k, n-k+1))
        hi = per_cycle(beta.isf(alpha, k+1, n-k))
        results.append(dict(d=p.d, a=p.a, b=p.b, lo=lo, hi=hi, **estimates(k, n, p.paper_L)))
    write_csv(out/'ideal_confirm.csv', results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--reuse', action='store_true', help='Read the d=7 counts already in out')
    mode.add_argument('--probe', action='store_true', help='Only run the ten-point direct check')
    mode.add_argument('--confirm', action='store_true', help='Repeat the three ideal points with fresh seeds')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.confirm:
        confirm(args.out, args.workers)
    elif args.probe:
        with ProcessPoolExecutor(args.workers) as pool:
            rows = [r for batch in pool.map(probe, DISTANCES) for r in batch]
        write_csv(args.out/'ideal_probe.csv', rows)
    else:
        if not args.reuse:
            generate(args.out, args.workers)
        compare(args.out)
