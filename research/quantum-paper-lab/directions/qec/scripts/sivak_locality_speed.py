"""Gate-level diagnostic for Fig. 5c, separate from the logical convergence rate."""
from collections import defaultdict

import numpy as np

from sivak_scaling import DISTANCES, read, write_csv
from sivak_size import SIZE
from sivak_speed import EXTENDED, RESULT, base_seed
from sivak_static import Memory


def strata(env):
    """Group physical control channels by arity and incident reward multiset."""
    links = env.mask.tocsc()
    attributes = list(zip(env.mask.getnnz(axis=1), env.counts))
    groups = defaultdict(list)
    for i in range(env.n):
        # add_learnable_noise packs one channel per qubit, then one per CZ pair.
        kind = '1Q' if i < 2*env.d**2-1 else 'CZ'
        rows = links.indices[links.indptr[i]:links.indptr[i+1]]
        signature = tuple(sorted(attributes[j] for j in rows))
        groups[kind, signature].append(i)
    return groups


def residuals(roots, d):
    """Return run × epoch × gate errors above the common p=0 floor."""
    floor = np.load(roots['A']/'r1'/f'P30_d{d}'/'rates_-1.npy')
    values = []
    for root in roots.values():
        for r in (1, 2):
            path = root/f'r{r}'/f'P30_d{d}'
            run = read(path, 'completed')
            if ((run.d, run.P, run.seed, run.epochs) != (d, 30, base_seed(r, d), 500)
                    or not np.array_equal(floor, np.load(path/'rates_-1.npy'))):
                raise ValueError(f'Incompatible training or floor at {path}')
            values.append(np.stack([np.load(path/f'rates_{t}.npy') for t in EXTENDED]))
    a = np.stack(values)-floor
    if a.shape[-1] != 6*d*d-4*d-1 or not np.all(np.isfinite(a) & (a >= 0)):
        raise ValueError(f'Invalid residuals at d={d}')
    return a


def common_weights(groups):
    shared = sorted(set.intersection(*(set(g) for g in groups)))
    if not shared:
        raise ValueError('No shared gate strata')
    n = np.array([[len(g[s]) for s in shared] for g in groups])
    fractions = n/n.sum(axis=1, keepdims=True)
    return shared, n.sum(axis=1), fractions, fractions.mean(axis=0)


def speed(e):
    """Percentage of residual physical error removed per epoch, fitted after averaging."""
    x, y = e[:, 1:-1], 5*(e[:, :-2]-e[:, 2:])
    return (x*y).sum(axis=1)/(x*x).sum(axis=1)


def analyze(roots, output):
    if len(set(roots.values())) != len(roots):
        raise ValueError('Distinct sensitivity instances required')
    names = [f'{a}{r}' for a in roots for r in (1, 2)]
    errors = {d: residuals(roots, d) for d in DISTANCES}
    groups = {d: strata(Memory(d, 30)) for d in DISTANCES}
    layers = {(g, s): dict(gate=g, rewards='+'.join(f'{n}x{c}' for n, c in s),
                           **{f'd{d}': len(groups[d].get((g, s), ())) for d in DISTANCES})
              for g, s in sorted(set.union(*(set(v) for v in groups.values())))}
    fits, traces, trends = [], [], []
    for start in (3, 5, 7):
        ds = range(start, 16, 2)
        shared, n, original, target = common_weights([groups[d] for d in ds])
        weights = dict(zip(shared, target))
        for sig, row in layers.items():
            row[f'weight_from_{start}'] = weights.get(sig, 0.)
        first = {}
        for i, d in enumerate(ds):
            a = errors[d]
            means = np.stack([a[:, :, groups[d][s]].mean(axis=2) for s in shared], axis=2)
            for mode, e in [('all', a.mean(axis=2)), ('shared', means @ original[i]),
                            ('standardized', means @ target)]:
                key = dict(min_d=start, mode=mode)
                for t, values in zip(EXTENDED, e.T):
                    traces.append(dict(**key, d=d, epoch=t, **dict(zip(names, values))))
                rates = speed(e)
                stats = dict(zip(names, rates))
                stats.update(zip(roots, rates.reshape(-1, 2).mean(axis=1)))
                stats['mean'] = rates.mean()
                fits.append(dict(**key, d=d, shared_layers=len(shared), shared_gates=n[i],
                                 gates=a.shape[2], coverage=n[i]/a.shape[2], **stats))
                if d == start:
                    first[mode] = stats
                if d == 15:
                    trends.append(dict(**key, **{k: v/first[mode][k]-1 for k, v in stats.items()}))
    output.mkdir(parents=True, exist_ok=True)
    for filename, rows in [('strata', list(layers.values())), ('traces', traces),
                           ('speeds', fits), ('trends', trends)]:
        write_csv(output/f'{filename}.csv', rows)


if __name__ == '__main__':
    analyze({'A': RESULT, 'B': SIZE}, SIZE/'local')
