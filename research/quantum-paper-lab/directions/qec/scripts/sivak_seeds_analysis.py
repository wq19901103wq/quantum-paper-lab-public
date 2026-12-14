"""Fig. 5c at d=13 and 15: separate training-key variation from decoder error."""
import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from sivak_precision import cached
from sivak_precision_analysis import D as PREVIOUS_D, additional, combine, previous
from sivak_scaling import DATA, DISTANCES, read, write_csv
from sivak_seeds import DISTANCES as D, EXTENDED, OUTPUT, PRECISION, REPEATS, plan
from sivak_size_analysis import METHODS, TIMES, fit, select, verify_rates
from sivak_speed import base_seed
from sivak_speed_analysis import coordinates, reference, trajectories
from sivak_static import BATCH, CYCLES, EPOCHS, SHOTS, per_cycle

RUNS = tuple(f'{g}{r}' for g in 'AB' for r in range(1, 5))
SETS = dict(old=slice(0, 2), new=slice(2, 4), all=slice(None))


def observations(distances=D, output=OUTPUT, base=None):
    if base is None:
        base = combine(previous(), additional(PRECISION/'blocks'))
    old, n, floor, total = base
    ix = [PREVIOUS_D.index(d) for d in distances]
    n = n[ix]
    counts = np.full((len(RUNS), *n.shape), -1, dtype=int)
    counts[[0, 1, 4, 5]] = old[:, ix]
    arrays = any(output.glob('?/r*/P30_d*/state.npz'))
    for g, seed in [('A', 100), ('B', 200)]:
        if arrays:
            verify_rates(output/g, seed, distances, REPEATS)
        for r, d in product(REPEATS, distances):
            path = output/g/f'r{r}'/f'P30_d{d}'
            job, log = read(path, 'completed'), read(path, 'training')
            key = base_seed(r, d)
            if ((job.d, job.P, job.seed, job.epochs, job.candidates, job.shots, job.cycles,
                 job.controls) != (d, 30, key, 500, 40, 4096, 10, 30*(6*d*d-4*d-1))
                    or not np.array_equal(log.epoch, np.arange(EPOCHS))
                    or not np.array_equal(log.seed, key+BATCH*log.epoch)
                    or (arrays and log.baseline[0] != np.load(path/'baseline.npy').mean())):
                raise ValueError(f'Incompatible training record {path}')
    seeds = set()
    for job, path in plan(distances, output):
        d, r, t, seed, shots = job
        row = cached(job, output/'blocks', path)
        run = path.parents[2].name + str(r)
        i, j, k = RUNS.index(run), distances.index(d), EXTENDED.index(t)
        if (counts[i, j, k] >= 0 or seed in seeds or shots != n[j, k]
                or (arrays and not path.is_file())):
            raise ValueError(f'Incompatible measurement {path}')
        seeds.add(seed)
        counts[i, j, k] = row.failures
    if (counts < 0).any():
        raise ValueError('Incomplete measurement grid')
    return counts, n, floor[ix], total[ix]


def paper_data(distances=D):
    curves = reference(EXTENDED)[[DISTANCES.index(d) for d in distances]]
    points = read(DATA, 'paired')
    scatter = []
    for d in distances:
        a = points[(points.d == d) & np.isin(points.epoch, TIMES)]
        a = a[np.argsort(a.epoch)]
        if not np.array_equal(a.epoch, TIMES):
            raise ValueError(f'Incomplete Fig. 5c at d={d}')
        scatter.append([a.x, a.y])
    return curves, np.asarray(scatter)


def aligned(obs, paper, distances=D):
    q, ok = trajectories(*obs, paper, near=True, distances=distances)
    return q, ok, select(q, ok, 'late')


def change(a):
    return a[..., 1]/a[..., 0]-1


def estimates(q, mask, method, scatter):
    # fit() appends a pooled column. Keep only distance-specific slopes.
    b = fit(q, mask, method)[..., :-1]
    paper = b[..., 0, :]
    result = {}
    if method == 'reciprocal':
        result['fig5b_reciprocal'] = paper
        x, y = scatter[:, 0], scatter[:, 1]
        use = mask[..., 0, :, :]
        paper = (use*x*y).sum(-1)/(use*x*x).sum(-1)
    result['reference'] = paper
    local = b[..., 1:, :]
    paired = (local[..., :4, :]+local[..., 4:, :])/2
    for name, ix in SETS.items():
        result[name] = paired[..., ix, :].mean(-2)
    if b.ndim == 2:
        result.update(zip(RUNS, local))
        result.update({f'r{i+1}': row for i, row in enumerate(paired)})
        for group, values in [('A',local[:4]), ('B',local[4:])]:
            for name, ix in SETS.items():
                result[f'{group}_{name}'] = values[ix].mean(0)
    return result


def band(method, noise, source, values):
    for metric, data in [('d13', values[:,0]), ('d15', values[:,1]), ('change', change(values))]:
        lo, mid, hi = np.quantile(data, [.025, .5, .975])
        yield dict(method=method, noise=noise, source=source, metric=metric,
                   low=lo, median=mid, high=hi, draws=len(data))


def seed_checks(pairs, method):
    # Rows are A/B averages. Draw each distance independently, including repeated keys.
    bands, deleted = [], []
    for source, ix in SETS.items():
        a = pairs[ix]
        n = len(a)
        ids = np.array(list(product(range(n), repeat=n)))
        means = a[ids].mean(1)
        draws = np.column_stack([np.repeat(means[:,0], len(ids)), np.tile(means[:,1], len(ids))])
        bands.extend(band(method, 'training_keys', source, draws))
        for j, d in enumerate(D):
            for i, r in enumerate(np.arange(1, 5)[ix]):
                val = a.mean(0)
                val[j] = np.delete(a[:, j], i).mean()
                deleted.append(dict(method=method, source=source, omitted_d=d, omitted_r=r,
                                    d13=val[0], d15=val[1], change=change(val)))
    return bands, deleted


def decoder_checks(obs, paper, scatter, draws=10_000, seed=20261214, *, noise='decoder',
                   distances=D, summarizer=band):
    """Use identical draws for joint and component checks on the same observations."""
    if noise not in ('decoder', 'ideal', 'policy'):
        raise ValueError(noise)
    k, n, floor, total = obs
    rng = np.random.default_rng(seed)
    samples = {}
    hist = np.zeros(len(TIMES)+1, int)
    for first in range(0, draws, 250):
        size = min(250, draws-first)
        hits = rng.binomial(n, k/n, (size, *k.shape))
        ideal = rng.binomial(total, floor/total, (size, len(distances)))
        if noise == 'ideal':
            hits = np.broadcast_to(k, hits.shape)
        elif noise == 'policy':
            ideal = floor
        q, _, mask = aligned((hits, n, ideal, total), paper, distances)
        num = mask.sum(axis=(-3, -2, -1))
        hist += np.bincount(num, minlength=len(hist))
        keep = num >= 5
        if not keep.any():
            continue
        for method in METHODS:
            result = estimates(q[keep], mask[keep], method, scatter)
            for source in SETS:
                samples.setdefault((method, source), []).append(result[source])
    rows = [r for (method, source), parts in samples.items()
            for r in summarizer(method, noise, source, np.concatenate(parts))]
    return rows, dict(seed=seed, draws=draws, retained=int(hist[5:].sum()), by_point_count=hist.tolist())


def centre_rows(q, ok, mask, scatter, distances=D):
    """Keep the paper's plotted coordinates separate from derivatives of Fig. 5b."""
    x, y = coordinates(q, 'caption')
    rx, ry = coordinates(q, 'reciprocal')
    rx[0], ry[0] = scatter[:, 0], scatter[:, 1]
    for i, j, l in np.ndindex(ok.shape):
        take = ok[i,j,l]
        yield dict(run=('paper', *RUNS)[i], d=distances[j], epoch=TIMES[l],
                   included=mask[0,0,l], eligible=take,
                   x=x[i,j,l] if take else None, y=y[i,j,l] if take else None,
                   rx=rx[i,j,l] if take else None, ry=ry[i,j,l] if take else None)


def fit_rows(q, mask, scatter):
    """Compare group means only. Equal seed indices across distances are independent."""
    if mask.sum() < 5:
        return
    for method in METHODS:
        result = estimates(q, mask, method, scatter)
        ref = result['reference']
        for name, v in result.items():
            aggregate = name not in RUNS and name not in ('r1', 'r2', 'r3', 'r4')
            yield dict(method=method, source=name, d13=v[0], d15=v[1],
                       change=change(v) if aggregate else None, delta13=v[0]-ref[0],
                       delta15=v[1]-ref[1], delta_change=change(v)-change(ref) if aggregate else None)


def analyze(folder):
    folder.mkdir(exist_ok=True, parents=True)
    obs = observations()
    k, n, floor, total = obs
    paper, scatter = paper_data()
    q, ok, mask = aligned(obs, paper)
    used = mask[0, 0]
    tables = {s: [] for s in ('counts', 'centres', 'fits', 'sampling', 'leave_one_out')}
    for j, d in enumerate(D):
        for name, t, hits, shots in [('ideal', -1, floor[j], total[j])]+[
                (run, t, k[i,j,l], n[j,l]) for i,run in enumerate(RUNS) for l,t in enumerate(EXTENDED)]:
            tables['counts'].append(dict(d=d, run=name, epoch=t, failures=hits, shots=shots,
                                         ler=per_cycle(hits/shots)))
    tables['centres'].extend(centre_rows(q, ok, mask, scatter))
    tables['fits'].extend(fit_rows(q, mask, scatter))
    bands, stats = decoder_checks(obs, paper, scatter)
    if used.sum() >= 5:
        tables['sampling'].extend(bands)
        for method in METHODS:
            result = estimates(q, mask, method, scatter)
            pairs = np.array([result[f'r{i}'] for i in range(1, 5)])
            bands, deleted = seed_checks(pairs, method)
            tables['sampling'].extend(bands)
            tables['leave_one_out'].extend(deleted)
    for name, rows in tables.items():
        path = folder/f'{name}.csv'
        if rows:
            write_csv(path, rows)
        elif path.exists():
            raise ValueError(f'Stale table {path}. Use a new output directory.')
    metrics = dict(paper_reproduced=False, distances=D, reused_runs=8, new_runs=8,
                   independent_training_keys_per_distance=4, fixed_omega_per_distance=2,
                   new_training_shots=8*EPOCHS*BATCH*SHOTS, new_baseline_shots=8*BATCH*SHOTS,
                   new_policy_shots=int(4*n.sum()), cycles=CYCLES, common_epochs=TIMES[used].tolist(),
                   comparable=bool(used.sum() >= 5), decoder=stats,
                   comparison=[r for r in tables['fits'] if r['source'] in ('reference', *SETS)])
    (folder/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    analyze(parser.parse_args().output)
