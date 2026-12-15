"""Recompute Peters Fig. 4 paired statistics from episode arrays using count matrices."""
import argparse
import csv
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.stats import t

DATA = Path(__file__).resolve().parents[1] / 'references/peters/energy'
OLD = Path(__file__).resolve().parents[1] / 'results/peters-sac-20261212'
METRICS = ('546us', 'trapped_546us', 'full_trajectory')
METHODS = ('mlp', 'mlp_large', 'affine', 'differentiator', 'kalman', 'particle')
SCENARIOS = ('nominal', 'hot_delta12p5')
DRAWS, SEED = 10000, 4026


def counts(rng, samples, draws):
    """One column per shared test seed. Each row is a resampled cohort."""
    idx = rng.integers(samples, size=(draws, samples))
    idx += samples * np.arange(draws)[:, None]
    return np.bincount(idx.ravel(), minlength=draws*samples).reshape(draws, samples)


def estimate(x, rng, draws=DRAWS):
    """Rows of x are metric-policy pairs. Missing values depend on each pair."""
    mask = np.isfinite(x).astype(float)
    energies = np.where(mask, x, 0.)
    blocks = []
    for start in range(0, draws, 250):
        w = counts(rng, x.shape[1], min(draws-start, 250)).astype(float)
        den = w @ mask.T
        if np.any(den == 0):
            raise ValueError('empty cohort')
        blocks.append((w @ energies.T) / den)
    return np.nanmean(x, axis=1), np.vstack(blocks)


def aggregate(point, boot):
    # Mean pairwise squared separation / 2 equals unbiased variance.
    # Subtract the test noise of seed contrasts, not of unpaired means.
    n = len(point)
    variance = 0.
    if n > 1:
        centered = boot - boot.mean(axis=1, keepdims=True)
        noise = centered.var(axis=0, ddof=1).sum()/(n-1)
        variance = max(0., point.var(ddof=1)-noise)/n
    return point.mean(), boot.mean(axis=1), (variance, max(1, n-1))


def compare(mean, replicas, terms, episodes):
    v = replicas.var(ddof=1)
    parts = [(v, episodes-1), *terms]
    total = sum(a for a, _ in parts)
    if not total:
        return mean, 0., mean, mean
    df = total**2 / sum(a*a/n for a, n in parts)
    se = np.sqrt(total)
    width = t.ppf(.975, df) * se
    return mean, se, mean-width, mean+width


def input_data(z, scenario, side, root):
    data, groups = [], {}
    for name in dict.fromkeys(k.split('/')[1] for k in z if k.startswith(scenario+'/')):
        key = scenario+'/'+name+'/'
        retained, energy, avg = (z[key+k] for k in ('retained', 'energy20', 'energy_time_mean'))
        if not np.array_equal(np.isfinite(avg), retained):
            raise ValueError('time average must be present exactly for survivors')
        if side == 'retrained' and name in METHODS[:3]:
            for i, seed in enumerate((11, 22, 33, 44, 55)):
                with np.load(root / 'evaluations' / f'{name}_{seed}_{scenario}.npz') as old:
                    np.testing.assert_array_equal(old['seeds'], np.arange(3000000, 3001000))
                    np.testing.assert_array_equal(old['energy20'], energy[i])
                    np.testing.assert_array_equal(old['retained'], retained[i])
                    curve = old['curve_mean']
                    integral = (curve.sum() - (curve[0]+curve[-1])/2) / (len(curve)-1)
                    np.testing.assert_allclose(np.nanmean(avg[i]), integral, rtol=0, atol=1e-10)
        for metric, x in zip(METRICS, (np.where(retained, energy, np.nan), energy, avg)):
            groups[metric, name] = slice(len(data), len(data)+len(x))
            data.extend(x)
    return np.stack(data), groups


def calculate(side, path, root=OLD):
    rng = np.random.default_rng(SEED)
    rows = {}
    with np.load(path / (side+'.npz'), allow_pickle=False) as z:
        for scenario in SCENARIOS:
            data, groups = input_data(z, scenario, side, root)
            point, bootstrap = estimate(data, rng)
            for metric in METRICS:
                summary = {k: aggregate(point[v], bootstrap[:, v])
                           for (m, k), v in groups.items() if m == metric}
                for name, (mu, values, term) in summary.items():
                    rows[scenario, metric, name, ''] = compare(mu, values, [term], data.shape[1])[:2]
                for left, right in itertools.combinations(summary, 2):
                    x, a, v = summary[left]
                    y, b, w = summary[right]
                    rows[scenario, metric, left, right] = compare(x-y, a-b, [v, w], data.shape[1])
    expected = json.loads((path / (side+'.json')).read_text())
    refs = {}
    for scenario, g in expected.items():
        for metric in METRICS:
            for name, params in g['controllers'].items():
                target = params[metric]
                refs[scenario, metric, name, ''] = (target['mean_uK'], target['se_uK'])
            for row in g['paired_differences_'+metric]:
                refs[scenario, metric, row['left'], row['right']] = (
                    row['difference_uK'], row['se_uK'], *row['ci95_uK'])
    if rows.keys() != refs.keys():
        raise ValueError('incomplete set of controller comparisons')
    for key, ref in refs.items():
        np.testing.assert_allclose(rows[key], ref, rtol=0, atol=1e-8, err_msg=str(key))
    return rows


def run(out, path=DATA):
    author, local = [calculate(side, path) for side in ('author', 'retrained')]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['scenario', 'metric', 'left', 'right', 'author_uK', 'retrained_uK',
                         'delta_uK', 'author_se', 'retrained_se', 'author_lo', 'author_hi',
                         'retrained_lo', 'retrained_hi'])
        for key, a in author.items():
            b = local[key]
            values = [a[0], b[0], b[0]-a[0], a[1], b[1]]
            if key[3]:
                values.extend([*a[2:], *b[2:]])
            writer.writerow([*key, *(f'{v:.8f}' for v in values), *(['']*4 if not key[3] else [])])
    rankings = {side: {m: sorted(METHODS, key=lambda name: records[SCENARIOS[1], m, name, ''][0])
                       for m in METRICS} for side, records in [('author', author), ('retrained', local)]}
    report = dict(paper_reproduced=False, units='microkelvin', draws=DRAWS, seed=SEED,
                  episode_evaluations=30000, means=sum(not k[-1] for k in author),
                  paired_differences=sum(bool(k[-1]) for k in author),
                  scalars_checked_per_side=sum(map(len, author.values())), max_allowed_error=1e-8,
                  hot_six_feedback_rankings=rankings, same_input_recalculation_passed=True)
    out.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--data', type=Path, default=DATA)
    args = parser.parse_args()
    run(args.output, args.data)
