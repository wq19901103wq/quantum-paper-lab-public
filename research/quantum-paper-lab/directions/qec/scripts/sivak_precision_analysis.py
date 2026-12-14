"""Matched-structure Fig. 5c fits from the frozen-policy decoder counts."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from sivak_precision import OUTPUT, BLOCKS, EPOCHS, cached, plan
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_size import EARLY, EXTENDED, SIZE
from sivak_size_analysis import LABELS, METHODS, fit, groups, paired_observations, select
from sivak_speed_analysis import coordinates, reference, slopes, support, trajectories
from sivak_static import interval, per_cycle
from sivak_static_analysis import MIN_COUNT

D = tuple(BLOCKS)
PAIRS = list(combinations(range(len(D)), 2))
METRICS = [f'd{d}' for d in D]+[f'd{D[j]}_over_d{D[i]}_minus_1' for i,j in PAIRS]
LATE = np.array(EXTENDED)


def structural_match(folder):
    """Count a reward incident on m gates once, even with repeated reward signatures."""
    table = read(SIZE/'local', 'strata')
    local = read(DATA, 'locality')
    rows, weights = [], {}
    for d in DISTANCES:
        gates = table[f'd{d}']
        edges = Counter()
        for signature, number in zip(table.rewards, gates):
            for term in signature.split('+'):
                if number:
                    edges[tuple(map(int, term.split('x')))] += int(number)
        counts = {k: v//k[0] for k, v in edges.items()}
        loc = local[(local.d == d) & (local.basis == 'X')][0]
        if (any(v % k[0] for k,v in edges.items()) or sum(counts.values()) != d*d-1
                or sum(edges.values()) != loc.links or gates.sum() != 6*d*d-4*d-1
                or max(m for m,c in counts) != loc.group_max
                or sum(c*n for (m,c),n in counts.items()) != loc.detectors):
            raise ValueError(f'Inconsistent circuit structure at d={d}')
        weights[d] = gates/gates.sum(), {k: v/(d*d-1) for k,v in counts.items()}
        rows.append(dict(d=d, controls=30*gates.sum(), gate_types=np.count_nonzero(gates),
                         reward_types=len(counts), rewards=d*d-1, mean_gates=loc.group_mean,
                         max_gates=loc.group_max, interior=sum(v for (m,c),v in counts.items() if m == 25)))
    write_csv(folder/'structure.csv', rows)
    pairs = {}
    for a,b in combinations(DISTANCES, 2):
        g,u = weights[a]
        h,v = weights[b]
        pairs[a,b] = (np.abs(g-h).sum()/2,
                      sum(abs(u.get(k,0)-v.get(k,0)) for k in sorted(u.keys() | v.keys()))/2)
    write_csv(folder/'distances.csv', [dict(smaller=a, larger=b, gate_tv=x, reward_tv=y)
                                       for (a,b),(x,y) in pairs.items()])
    for k in (2, 3):
        for i in (0, 1):
            def worst(subset):
                return max(pairs[pair][i] for pair in combinations(subset, 2))
            if min(combinations(DISTANCES, k), key=worst) != D[-k:]:
                raise ValueError('The decoded distances do not minimize both structural distances')


def previous(early=False):
    a, b, k, n = paired_observations(early=early)
    ix = [DISTANCES.index(d) for d in D]
    return a[:, ix], b[ix], k[ix], n[ix]


def additional(blocks):
    hits = np.zeros((4,len(D),len(LATE)), dtype=int)
    trials = np.zeros_like(hits)
    floor = np.zeros(len(D), dtype=int)
    total = np.zeros_like(floor)
    jobs = list(plan())
    if len({j[3] for j in jobs}) != len(jobs):
        raise ValueError('Duplicate random stream')
    for job in jobs:
        d, r, t, seed, shots = job
        row = cached(job, blocks)
        i = D.index(d)
        if r == 0:
            floor[i] += row.failures
            total[i] += shots
        else:
            ix = (r-1, i, EXTENDED.index(t))
            hits[ix] += row.failures
            trials[ix] += shots
    if (not np.all(trials == trials[0]) or not np.all((trials > 0) == np.isin(LATE, EPOCHS))
            or not np.all(total > 0)):
        raise ValueError('Unequal or incomplete measurement schedule')
    return hits, trials[0], floor, total


def combine(old, new):
    if any(a.shape != b.shape for a,b in zip(old,new)):
        raise ValueError('Mismatched count or budget arrays')
    return tuple(a+b for a,b in zip(old,new))


def counts_table(source, obs):
    k, n, floor, total = obs
    rows = []
    for i, d in enumerate(D):
        for run, t, count, trials in [('ideal', -1, floor[i], total[i])]+[
                (name, epoch, k[r,i,j], n[i,j]) for r,name in enumerate(LABELS[1:])
                for j,epoch in enumerate(LATE) if n[i,j]]:
            lo, hi = interval(count, trials)
            rows.append(dict(source=source, d=d, run=run, epoch=t, failures=count, shots=trials,
                             ler=per_cycle(count/trials), lo=lo, hi=hi))
    return rows


def aligned(obs, paper, scope):
    q, ok = trajectories(*obs, paper, near=True, distances=D)
    mask = select(q, ok, scope)
    return q, ok, mask


def values(q, mask, stride, method):
    if method == 'log_gap':
        b = fit(q, mask, method)
    else:
        b = slopes(*coordinates(q, method, stride), mask)
    summary = {**dict(zip(LABELS, np.moveaxis(b, -2, 0))), **groups(b)}
    for name, v in summary.items():
        changes = np.stack([v[...,j]/v[...,i]-1 for i,j in PAIRS], axis=-1)
        summary[name] = np.concatenate([v[..., :-1], changes], axis=-1)
    summary['delta'] = summary['AB']-summary['paper']
    return summary


def intervals(obs, paper, scope, draws=10000, seed=20261214):
    k,n,floor,total = obs
    stride = 20 if scope.endswith('20') else 10
    rng = np.random.default_rng(seed)
    samples, retained = {}, Counter()
    low_count = 0
    shortfalls = np.zeros_like(k)
    for start in range(0, draws, 250):
        size = min(250, draws-start)
        hits = rng.binomial(n, k/n, size=(size,*k.shape))
        f = rng.binomial(total, floor/total, size=(size,len(D)))
        if stride == 20:
            # Exactly five candidate centres. Every endpoint and floor is required.
            short = hits < MIN_COUNT
            shortfalls += short.sum(axis=0)
            low_count += int((short.any(axis=(1,2,3)) | (f < MIN_COUNT).any(axis=1)).sum())
        cases = [('both', hits, f)]
        if scope in ('old','combined'):
            cases += [('floor', np.broadcast_to(k,hits.shape), f), ('policy', hits, floor)]
        for noise,a,c in cases:
            q, _, mask = aligned((a,n,c,total), paper, scope)
            keep = mask.sum(-1).min(axis=(-2,-1)) >= 5
            retained[noise] += int(keep.sum())
            if not keep.any():
                continue
            methods = METHODS if scope == 'combined' and noise == 'both' else ['caption']
            for method in methods:
                result = values(q[keep], mask[keep], stride, method)
                for name in ('A','B','AB','delta'):
                    samples.setdefault((noise,method,name), []).append(result[name])
    rows = []
    for (noise,method,name), parts in samples.items():
        bounds = np.quantile(np.concatenate(parts), [.025,.5,.975], axis=0)
        for metric,(lo,mid,hi) in zip(METRICS, bounds.T):
            rows.append(dict(scope=scope, noise=noise, method=method, source=name,
                             metric=metric, low=lo, median=mid, high=hi))
    stats = dict(draws=draws, seed=seed, retained=dict(retained))
    if stride == 20:
        stats['rejected'] = dict(low_count=low_count, gap_only=draws-retained['both']-low_count)
        if shortfalls.any():
            r,i,j = np.unravel_index(shortfalls.argmax(), k.shape)
            stats['most_frequent_low_policy_count'] = dict(
                run=LABELS[r+1], d=D[i], epoch=int(LATE[::2][j]), draws=int(shortfalls[r,i,j]))
    return rows, stats


def compare(obs, scope, times, tables):
    paper = reference(times)[[DISTANCES.index(d) for d in D]]
    stride = times[1]-times[0]
    if not np.all(np.diff(times) == stride) or stride != (20 if scope.endswith('20') else 10):
        raise ValueError('Inconsistent grid')
    q, ok, mask = aligned(obs, paper, scope)
    x, y = coordinates(q, 'caption', stride)
    used = np.broadcast_to(mask, ok.shape)
    for r,i,j in np.ndindex(ok.shape):
        take = ok[r,i,j]
        tables['centres'].append(dict(scope=scope, run=LABELS[r], d=D[i], epoch=times[j+1],
                                      eligible=take, included=used[r,i,j],
                                      gap=x[r,i,j] if take else None, speed=y[r,i,j] if take else None))
    n = used.sum(-1)
    stats = dict(min_points=int(n.min()), max_points=int(n.max()), comparable=bool(n.min() >= 5))
    if scope == 'progress':
        stats['gap_range'] = support(x, ok)[:2]
    else:
        stats['common_epochs'] = times[1:-1][used[0,0]].tolist()
    if stats['comparable']:
        for method in METHODS if scope == 'combined' else ['caption']:
            result = values(q, mask, stride, method)
            for j, metric in enumerate(METRICS):
                row = {k: v[j] for k,v in result.items()}
                tables['fits'].append(dict(scope=scope, method=method, metric=metric, **row))
            if method == 'reciprocal':
                points = read(DATA,'paired')
                for j,d in enumerate(D):
                    a = points[(points.d == d) & np.isin(points.epoch, stats['common_epochs'])]
                    if sorted(a.epoch) != stats['common_epochs']:
                        raise ValueError(f'Incomplete Fig. 5c match for d={d}')
                    direct = a.x@a.y/(a.x@a.x)
                    tables['scatter'].append(dict(d=d, points=len(a), fig5c=direct,
                                                  fig5b=result['paper'][j], local=result['AB'][j],
                                                  delta=result['AB'][j]-direct))
    sample, stats['sampling'] = intervals(obs, paper, scope)
    # Successful resamples cannot make an underpopulated observed window eligible.
    if stats['comparable']:
        tables['sampling'].extend(sample)
    return stats


def analyze(folder):
    folder.mkdir(parents=True, exist_ok=True)
    structural_match(folder)
    old, new = previous(), additional(OUTPUT/'blocks')
    pooled = combine(old, new)
    tables = {s: [] for s in ('centres','fits','scatter','sampling','counts')}
    for label, obs in [('old',old), ('new',new), ('combined',pooled)]:
        tables['counts'].extend(counts_table(label, obs))
    early = previous(early=True)
    if not all(np.array_equal(a,b) for a,b in zip(early[2:], old[2:])):
        raise ValueError('Reference changed across windows')
    joined = tuple(np.concatenate([a,b], axis=-1) for a,b in zip(early[:2],pooled[:2]))+pooled[2:]
    cases = [('old', old, LATE), ('combined', pooled, LATE), ('progress', joined, np.r_[EARLY,LATE])]
    for name, obs in [('old20',old), ('new20',new)]:
        cases.append((name, (obs[0][..., ::2], obs[1][:, ::2], *obs[2:]), LATE[::2]))
    stats = {name: compare(obs, name, t, tables) for name,obs,t in cases}
    for label, rows in tables.items():
        path = folder/f'{label}.csv'
        if rows:
            write_csv(path, rows)
        elif path.exists():
            raise ValueError(f'Stale table {path}. Use a new output directory.')
    metrics = dict(paper_reproduced=False, distances=D, reused_runs=12, new_runs=0,
                   new_ideal_shots=int(new[3].sum()), new_policy_shots=int(4*new[1].sum()),
                   comparisons=stats, main=[r for r in tables['fits']
                                           if r['scope']=='combined' and r['method']=='caption'])
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    analyze(parser.parse_args().output)
