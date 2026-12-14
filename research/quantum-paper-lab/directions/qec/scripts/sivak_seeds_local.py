"""Physical-gate diagnostic for four training keys per distance, without logical decoding."""
import argparse
from pathlib import Path

import numpy as np

from sivak_locality_speed import common_weights, speed, strata
from sivak_scaling import read, write_csv
from sivak_seeds import DISTANCES, OUTPUT, REPEATS
from sivak_size import SIZE
from sivak_size_analysis import verify_rates
from sivak_speed import EXTENDED, RESULT, base_seed
from sivak_static import Memory
from sivak_stim import dependencies
from sivak_threshold import PAIRED

INSTANCES = {'A': (RESULT, 100), 'B': (SIZE, 200)}


def sensitivities(d):
    rows = read(PAIRED, 'joint')
    factor = rows[(rows.mode == 'arity') & (rows.P == 30)][0].extra_factor
    split = 2*d*d-1
    for k, (_, seed) in INSTANCES.items():
        model = dependencies()[2].MultiParamError(d, P=30, seed=seed+d, mean_omega=.004/30)
        omega = model.omega * factor
        for kind, values in [('all', omega), ('1Q', omega[:split]), ('CZ', omega[split:])]:
            low, mid, high = np.quantile(values, [.05, .5, .95])
            yield dict(d=d, instance=k, seed=seed+d, gate=kind, parameters=values.size,
                       mean=values.mean(), p05=low, p50=mid, p95=high)


def residuals(d, runs):
    samples = []
    for root, r in runs.values():
        path = root/f'r{r}'/f'P30_d{d}'
        row = read(path, 'completed')
        if (row.d, row.P, row.seed, row.epochs) != (d, 30, base_seed(r, d), 500):
            raise ValueError(f'Incompatible run {path}')
        rates = np.stack([np.load(path/f'rates_{t}.npy') for t in EXTENDED])
        samples.append(rates-np.load(path/'rates_-1.npy'))
    a = np.stack(samples)
    if a.shape != (8, len(EXTENDED), 6*d*d-4*d-1) or not np.all(np.isfinite(a) & (a >= 0)):
        raise ValueError(f'Invalid gate residuals at d={d}')
    return a


def analyze(*, matched=False, output=None):
    extra = {d: OUTPUT for d in DISTANCES}
    if matched:
        from sivak_matched import NEW, OUTPUT as triplet
        extra.update({d: triplet for d in NEW})
    distances = sorted(extra)
    for k, (root, seed) in INSTANCES.items():
        verify_rates(root, seed, distances)
        for d, folder in extra.items():
            verify_rates(folder/k, seed, (d,), REPEATS)
    groups = [strata(Memory(d, 30)) for d in distances]
    shared, n, original, target = common_weights(groups)
    layers = [dict(gate=kind, rewards='+'.join(f'{g}x{c}' for g, c in s),
                   **{f'd{d}': len(group[kind, s]) for d, group in zip(distances, groups)},
                   **{f'weight{d}': v for d, v in zip(distances, weights)}, target=w)
              for (kind, s), weights, w in zip(shared, original.T, target)]
    fits, traces = [], []
    for i, d in enumerate(distances):
        runs = {f'{k}{r}': (root if r <= 2 else extra[d]/k, r)
                for k, (root, _) in INSTANCES.items() for r in (1, 2, *REPEATS)}
        a = residuals(d, runs)
        if n[i] != a.shape[2]:
            raise ValueError(f'Unmatched gate classes at d={d}')
        means = np.stack([a[:, :, groups[i][s]].mean(axis=2) for s in shared], axis=2)
        for mode, e in [('all', a.mean(axis=2)), ('standardized', means @ target)]:
            for t, values in zip(EXTENDED, e.T):
                traces.append(dict(d=d, mode=mode, epoch=t, **dict(zip(runs, values))))
            rates = speed(e)
            by_instance = rates.reshape(2, 4)
            fits.append(dict(d=d, mode=mode, **dict(zip(runs, rates)),
                             A=by_instance[0].mean(), B=by_instance[1].mean(),
                             old=by_instance[:, :2].mean(), new=by_instance[:, 2:].mean(),
                             mean=rates.mean()))
    out = (output or extra[distances[0]])/'local'
    out.mkdir(exist_ok=True, parents=True)
    write_csv(out/'omega.csv', [row for d in distances for row in sensitivities(d)])
    write_csv(out/'strata.csv', layers)
    write_csv(out/'traces.csv', traces)
    write_csv(out/'speeds.csv', fits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--matched', action='store_true', help='Include d=11 in the common weights')
    parser.add_argument('--output', type=Path, help='Parent of the local/ folder')
    analyze(**vars(parser.parse_args()))
