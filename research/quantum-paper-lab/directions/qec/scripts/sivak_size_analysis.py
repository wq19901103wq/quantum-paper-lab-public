"""Do near-optimum Fig. 5c trends persist across gate sensitivity draws?"""
import argparse
import json
from pathlib import Path

import numpy as np

from sivak_scaling import DISTANCES, read, write_csv
from sivak_size import EARLY, EXTENDED, OFFSET, RESULT, SIZE
from sivak_speed import base_seed
from sivak_speed_analysis import (DS, contrasts, coordinates, digitized, observations,
                                  reference, slopes, support, trajectories)
from sivak_static import BATCH, EPOCHS, SHOTS
from sivak_stim import dependencies
from sivak_threshold import PAIRED

TIMES = np.asarray(EXTENDED)[1:-1]
LABELS = ('paper', 'A1', 'A2', 'B1', 'B2')
METHODS = ('caption', 'reciprocal', 'log_gap')


def verify_rates(source, seed, distances=DISTANCES, repeats=(1, 2)):
    """Check Ω, paired initialization and last policy against the saved rate vectors."""
    model = dependencies()[2].MultiParamError
    rows = read(PAIRED, 'joint')
    calibration = rows[(rows.mode == 'arity') & (rows.P == 30)][0]
    for d in distances:
        gates = model(d, P=30, seed=seed+d, mean_omega=.004/30)
        gates.omega *= calibration.extra_factor
        gates.irreducible_error[:2*d*d-1] = calibration.a
        gates.irreducible_error[2*d*d-1:] = calibration.b
        for r in repeats:
            path = source/f'r{r}'/f'P30_d{d}'
            with np.load(path/'state.npz') as state:
                if int(state['epoch']) != EPOCHS:
                    raise ValueError(f'Incomplete policy {path}')
                final = state['params'][:gates.n_params]
            start = np.random.default_rng(base_seed(r, d)).uniform(-2, 2, gates.n_params)
            for t, p in ((-1, np.zeros_like(start)), (0, start), (EPOCHS, final)):
                if not np.array_equal(gates.get_error(0, p), np.load(path/f'rates_{t}.npy')):
                    raise ValueError(f'Unexpected gate rates {path}, epoch {t}')


def paired_observations(*, early=False):
    window = dict(early_only=early, extend=not early)
    a, trials, k, n = observations(RESULT, **window)
    b, trials_b, kb, nb = observations(SIZE, repeats=2, paired_offset=OFFSET, **window)
    if not all(np.array_equal(x, y) for x, y in ((trials, trials_b), (k, kb), (n, nb))):
        raise ValueError('The two designs must share the same budget and ideal controls')
    return np.concatenate([a[1:], b]), trials, k, n


def fit(q, mask, method):
    """Fit each run separately. Last column is pooled across distances."""
    if method != 'log_gap':
        return slopes(*coordinates(q, method), mask)
    # Eq. (9), one intercept per trajectory. Only the shared centres enter the log.
    x = (TIMES - (TIMES*mask).sum(-1, keepdims=True)/mask.sum(-1, keepdims=True))
    gap = np.where(mask, 1-q[..., 1:-1], 1.)
    return slopes(np.broadcast_to(x, gap.shape), -100*np.log(gap), mask)


def groups(b):
    """Average slopes within each Ω before computing endpoint ratios."""
    a = b[..., 1:3, :].mean(-2)
    c = b[..., 3:5, :].mean(-2)
    return {'paper': b[..., 0, :], 'A': a, 'B': c, 'AB': (a+c)/2}


def effects(values):
    # Extra comparison for distances with full local coverage, using the same fit.
    from_seven = values[..., -2]/values[..., list(DS).index(7)]-1
    return np.concatenate([contrasts(values), from_seven[..., None]], axis=-1)


def summary(b):
    metrics = {}
    for key, values in groups(b).items():
        metrics[key] = np.concatenate([values, effects(values)], axis=-1)
    metrics['B-A'] = metrics['B']-metrics['A']
    metrics['AB-paper'] = metrics['AB']-metrics['paper']
    return metrics


def select(q, ok, scope):
    if scope == 'progress':
        return support(coordinates(q, 'caption')[0], ok)[2]
    return ok.all(axis=(-3, -2), keepdims=True)


def resample(obs, paper, draws=10000, seed=20261214, *, scope='late'):
    """Condition on training. One ideal draw per d, including when taking B minus A."""
    counts, trials, k, n = obs
    rng = np.random.default_rng(seed)
    data = {}
    retained = {}
    for first in range(0, draws, 250):
        size = min(250, draws-first)
        hits = rng.binomial(trials, counts/trials, (size, *counts.shape))
        floor = rng.binomial(n, k/n, (size, len(n)))
        cases = [('both', hits, floor)]
        if scope == 'late':
            cases += [('policy', hits, k), ('floor', np.broadcast_to(counts, hits.shape), floor)]
        for noise, a, b in cases:
            q, ok = trajectories(a, trials, b, n, paper, near=scope != 'middle')
            mask = select(q, ok, scope)
            keep = mask.sum(-1).min(axis=(-2, -1)) >= 5
            retained[noise] = retained.get(noise, 0)+int(keep.sum())
            if not keep.any():
                continue
            for method in METHODS if scope == 'late' and noise == 'both' else ('caption',):
                for name, values in summary(fit(q[keep], mask[keep], method)).items():
                    data.setdefault((noise, method, name), []).append(values)
    rows = []
    metrics = [f'd{d}' for d in DS]+['all', 'endpoint', 'slope_per_two', 'from_seven']
    for (noise, method, name), samples in data.items():
        limits = np.quantile(np.concatenate(samples), [.025, .5, .975], axis=0)
        for metric, (lo, mid, hi) in zip(metrics, limits.T):
            rows.append(dict(noise=noise, method=method, source=name, metric=metric,
                             low=lo, median=mid, high=hi))
    return rows, dict(draws=draws, seed=seed, retained=retained)


def compare(q, ok, folder, *, scope='late', times=TIMES):
    mask = select(q, ok, scope)
    epochs = times[mask.all(axis=(0, 1))].tolist()
    x, y = coordinates(q, 'caption')
    used = np.broadcast_to(mask, ok.shape)
    write_csv(folder/'centres.csv', [
        dict(source=LABELS[r], d=DS[i], epoch=times[j], eligible=ok[r,i,j],
             included=used[r,i,j], gap=x[r,i,j] if ok[r,i,j] else None,
             speed=y[r,i,j] if ok[r,i,j] else None)
        for r, i, j in np.ndindex(ok.shape)])
    if mask.sum(-1).min() < 5:
        if scope != 'late':
            return epochs
        raise ValueError('Fewer than five shared centres. See centres.csv')
    if scope == 'late':
        digitized(epochs, folder)
    rows, trends = [], []
    for method in METHODS if scope == 'late' else ('caption',):
        b = fit(q, mask, method)
        ref, a, c, mean = groups(b).values()
        for i, d in enumerate([*DISTANCES, 'all']):
            rows.append(dict(method=method, d=d, **dict(zip(LABELS, b[:,i])),
                             A=a[i], B=c[i], B_minus_A=c[i]-a[i], mean=mean[i],
                             delta=mean[i]-ref[i], relative=mean[i]/ref[i]-1))
        values = {**dict(zip(LABELS, effects(b))), **{k: v[-3:] for k,v in summary(b).items()}}
        for j in (1, 2):
            values[f'B{j}-A{j}'] = effects(b[j+2])-effects(b[j])
        for source, (change, trend, from_seven) in values.items():
            trends.append(dict(method=method, source=source, endpoint=change,
                               slope_per_two=trend, from_seven=from_seven))
    write_csv(folder/'slopes.csv', rows)
    write_csv(folder/'trends.csv', trends)
    return epochs


def supplemental(folder):
    early, late = paired_observations(early=True), paired_observations()
    if not all(np.array_equal(a, b) for a, b in zip(early[2:], late[2:])):
        raise ValueError('Early and late measurements need the same ideal reference')
    epochs = np.array([*EARLY, *EXTENDED])
    if not np.all(np.diff(epochs) == 10):
        raise ValueError('Expected one observation per ten epochs')
    joined = [np.concatenate([a, b], axis=-1) for a, b in zip(early[:2], late[:2])]
    for scope in ('middle', 'progress'):
        path = folder/scope
        path.mkdir(exist_ok=True, parents=True)
        take = (epochs >= 120) & (epochs <= 190) if scope == 'middle' else slice(None)
        obs = (joined[0][..., take], joined[1][..., take], *early[2:])
        paper = reference(epochs[take])
        q, ok = trajectories(*obs, paper, near=scope != 'middle')
        common = compare(q, ok, path, scope=scope, times=epochs[take][1:-1])
        n = select(q, ok, scope).sum(-1)
        result = dict(paper_reproduced=False, min_points=int(n.min()), max_points=int(n.max()),
                      comparable=bool(n.min() >= 5), shared_early_shots=int(2*early[1].sum()))
        if scope == 'middle':
            result['common_epochs'] = common
        else:
            result['gap_range'] = support(coordinates(q, 'caption')[0], ok)[:2]
        samples, result['sampling'] = resample(obs, paper, scope=scope)
        if samples:
            write_csv(path/'sampling.csv', samples)
        (path/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')


def has_snapshots(root):
    # Exported gate rates alone do not allow replaying the training state.
    return any(root.glob('r*/P30_d*/state.npz'))


def analyze(folder):
    folder.mkdir(exist_ok=True, parents=True)
    obs = paired_observations()
    snapshots = has_snapshots(SIZE)
    if snapshots:
        verify_rates(RESULT, 100)
        verify_rates(SIZE, 200)
    paper = reference(EXTENDED)
    epochs = compare(*trajectories(*obs, paper, near=True), folder)
    samples, info = resample(obs, paper)
    if samples:
        write_csv(folder/'sampling.csv', samples)
    runs = 2*len(DS)
    results = dict(paper_reproduced=False, common_epochs=epochs, sampling=info,
                   ideal_failures=obs[2].tolist(), ideal_shots=obs[3].tolist(),
                   reused_runs=runs, new_runs=runs, new_training_shots=runs*EPOCHS*BATCH*SHOTS,
                   new_baseline_shots=runs*BATCH*SHOTS, new_eval_shots=int(2*obs[1].sum()),
                   verified_rates=snapshots)
    (folder/'metrics.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=SIZE)
    parser.add_argument('--progress', action='store_true', help='Also requires the early B counts')
    args = parser.parse_args()
    (supplemental if args.progress else analyze)(args.output)
