"""Compare new, frozen-controller simulations with Peters et al. af85637.

Read only the author's numeric files. Run the unmodified simulation drivers first
as described in PETERS_UPDATE_COMPARISON.md. No model fitting or selection.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

REV = 'af8563734883c9922476a176fb42d72713aafc60'
HASHES = {
    'data/source_data_fig4/manifest.json': 'f6f443ddc90b75296b3ae7935867c6998228001bfd4c84f17f50916602a75b61',
    'outputs/Fig4.json': '5e33923d0c36d4c531e18257336a2cf14ac4b939bd707319882984e659b5d528',
    'data/source_data_reward_noise/actors.npz': 'b870ced183e6d652759f2a4359901a0ceb7f7fa66bcbd367ff045bbbb770cfdc',
    'data/source_data_reward_noise/reward_noise.npz': '77b8f835553176347c0c10762db64543537d42e84bfa2750c70b0e51bb4a8384',
}
SEEDS = (11, 22, 33, 44, 55)
ARMS = ('sampled', 'mean_counts', 'mean_obs')
SCENARIOS = ('nominal', 'hot_delta12p5')
GRID = np.arange(0.005, 0.48, 0.005)


def same(a, b):
    return a.dtype == b.dtype and np.array_equal(a, b, equal_nan=a.dtype.kind == 'f')


def compare_bundle(reference, run):
    if set(reference) != set(run):
        raise ValueError('Missing or unexpected arrays in rerun')
    return [k for k in reference if not same(reference[k], run[k])]


def seed_mean(series):
    """Each training seed has the same weight, regardless of survivor count."""
    per_seed = np.nanmean(series, axis=1)
    if not np.all(np.isfinite(per_seed)):
        raise ValueError('A policy has no finite values')
    return float(per_seed.mean())


def reward_summary(data):
    if not np.array_equal(data['episode_seeds'], np.arange(6000000, 6001000)):
        raise ValueError('Wrong shot-noise test episode range')
    out = {}
    for arm in ARMS:
        for field in ('survived', 'energy_546us_uK', 'late_energy_uK'):
            values = np.array([data[f'{arm}_{seed}/{field}'] for seed in SEEDS])
            if values.shape != (5, 1000):
                raise ValueError('Expected five actors and 1000 episodes')
            out[arm, field] = seed_mean(values.astype(float)) * (100 if field == 'survived' else 1)
    return out


def kernel(speed, force, grid=GRID):
    """Average opposing acceleration in m/s², omitting low-support bins."""
    x, y = np.abs(speed), -np.sign(speed) * force
    curve = np.full(len(grid), np.nan)
    for i, v in enumerate(grid):
        mask = np.abs(x-v) < 0.04
        if mask.sum() < 300:
            continue
        w = np.exp(-0.5 * ((x[mask]-v)/0.01)**2)
        if w.sum()**2 >= 300 * np.square(w).sum():
            curve[i] = np.average(y[mask], weights=w)
    return curve


def summarize_curve(v, f, curve):
    peak = int(np.nanargmax(curve))
    if peak == np.flatnonzero(np.isfinite(curve))[-1]:
        raise ValueError('Peak not resolved before last visible bin')
    out = {'turnover_speed': GRID[peak], 'peak_friction': curve[peak]}
    for low, high in ((.14, .16), (.28, .32)):
        band = (np.abs(v) >= low) & (np.abs(v) < high)
        out[f'friction_{low}-{high}'] = (-np.sign(v[band])*f[band]).mean()
    return out


def grouped(bundle, policies):
    groups = {}
    for key in sorted(k for k in bundle if k.endswith('/episode')):
        prefix = key.split('/')[0]
        name, _ = prefix.rsplit('_T', 1)
        policy = policies[name]
        rows = groups.setdefault((policy['scenario'], policy['family']), [])
        rows.append([bundle[prefix+'/'+k].astype(float) for k in ('velocity', 'force')])
    return {key: np.concatenate(pairs, axis=1) for key, pairs in groups.items()}


def save_csv(path, header, rows):
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def evaluate(root, out):
    folder = root/'data/source_data_fig4'
    manifest = json.loads((folder/'manifest.json').read_text())
    hashes = {**HASHES, **{'data/source_data_fig4/'+k: v for k,v in manifest['files_sha256'].items()}}
    for path, digest in hashes.items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unexpected author input: {path}')
    table = json.loads((root/'outputs/Fig4.json').read_text())
    policies = {p['id']:p for p in manifest['policies']}
    results, curves, mismatches, counts = [], [], {}, {}

    def add(family, scenario, metric, ref, value):
        results.append((family, scenario, metric, ref, float(value), float(value-ref)))

    with np.load(root/'data/source_data_reward_noise/reward_noise.npz') as ref, \
            np.load(root/'outputs/reward_noise/reward_noise.npz') as actual:
        mismatches['reward_noise'] = compare_bundle(ref, actual)
        counts['reward_noise'] = len(ref)
        a, b = reward_summary(ref), reward_summary(actual)
        for arm, metric in a:
            add(arm, SCENARIOS[1], metric, a[arm,metric], b[arm,metric])

    mismatches['mlp_4x'] = []
    counts['mlp_4x'] = 0
    with np.load(folder/'evaluations.npz') as ref:
        for setting in SCENARIOS:
            energy, retained = [], []
            for seed in SEEDS:
                name = f'mlp_4x_{seed}_{setting}'
                with np.load(root/'outputs/fig4_evaluations'/(name+'.npz')) as data:
                    if str(data['noise_model']) != manifest['noise_model']:
                        raise ValueError('Wrong mlp_4x noise model')
                    for key in (k for k in ref if k.startswith(name+'/')):
                        counts['mlp_4x'] += 1
                        if not same(ref[key], data[key.split('/')[1]]):
                            mismatches['mlp_4x'].append(key)
                    retained.append(data['retained'])
                    energy.append(np.where(data['retained'], data['energy20'], np.nan))
            for metric, value in [('energy', seed_mean(energy)), ('retention',100*seed_mean(retained))]:
                add('mlp_4x', setting, metric, table[setting]['mlp_4x'][metric]['mean'], value)

    with np.load(folder/'friction_crossings.npz') as ref, \
            np.load(root/'outputs/friction_evaluations/friction_crossings.npz') as actual:
        mismatches['friction'] = compare_bundle(ref, actual)
        counts['friction'] = len(ref)
        orig, new = grouped(ref, policies), grouped(actual, policies)
        for (setting, family), (v,f) in new.items():
            curve = kernel(v,f)
            reference = kernel(*orig[setting, family])
            for x, a, b in zip(GRID, reference, curve):
                if np.isfinite(a) or np.isfinite(b):
                    curves.append((setting, family, x, a, b, b-a))
            for metric, value in summarize_curve(v, f, curve).items():
                add(family, setting, metric, table[setting][family][metric]['mean'], value)
    exact = not any(mismatches.values())
    if counts != {'mlp_4x':70, 'reward_noise':47, 'friction':529} or len(new) != 12:
        raise ValueError('Incomplete evaluation set')
    differing_runs = sorted({key.partition('/')[0] for key in mismatches['friction']})
    agreement = {f'{s}/{family}':sum(bool(abs(r[-1]) <= 1e-10) for r in curves
                                    if r[:2] == (s, family)) for s, family in new}
    ok = exact and len(results)==61 and all(abs(r[-1]) <= 1e-10 for r in results+curves)
    metrics = dict(author_revision=REV, paper_reproduced=False, passed=ok, frozen_checks_passed=ok,
                   input_sha256=hashes, array_counts=counts, mismatches=mismatches,
                   exact_reward=not mismatches['reward_noise'], exact_mlp_4x=not mismatches['mlp_4x'],
                   differing_friction_runs=len(differing_runs), matching_grid_points=agreement,
                   archive_pairs=sum(len(v) for v,_ in orig.values()),
                   max_abs_curve_delta=max(abs(r[-1]) for r in curves),
                   reward_episodes=15000, mlp_4x_episodes=10000, friction_episodes=96000,
                   crossing_pairs=sum(len(v) for v,_ in new.values()), visible_points=len(curves),
                   groups=len(new), summary_values=len(results),
                   max_abs_delta=max(abs(r[-1]) for r in results))
    out.mkdir(exist_ok=True, parents=True)
    save_csv(out/'comparison.csv', ('family','scenario','metric','author','simulation','delta'), results)
    save_csv(out/'curves.csv', ('scenario','family','speed_m_s','author_m_s2','simulation_m_s2','delta'), curves)
    (out/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    return ok


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', '--upstream', type=Path, default=Path('inputs/peters-af85637'))
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="Path ending in metrics.json")
    args = parser.parse_args()
    if args.output:
        if args.output.name != "metrics.json":
            parser.error("--output must end in metrics.json")
        args.outdir = args.output.parent
    raise SystemExit(0 if evaluate(args.source, args.outdir) else 1)
