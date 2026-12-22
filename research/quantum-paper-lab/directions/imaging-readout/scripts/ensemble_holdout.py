"""Anteneh v4 Fig. 5: paired single-network and ensemble errors under new trajectory sampling."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

ARCHIVE = Path(__file__).resolve().parents[1]/'results/ensemble-holdout-20261223'
PREVIOUS = ARCHIVE.parent/'ensemble-selection-20261221/estimates.csv'
NAMES = ('author', 'label-260121', 'label-260122', 'label-260123')
DELTA = np.linspace(0., 2.1, 40)
PLAN = ARCHIVE.parent/'ensemble-label-retrain-20261211/training-plan.json'
BOOT_SEED = 20261224
REPEATS = 2000


def old_metrics():
    """Load the previously evaluated pointwise RMSE and population variance pairs."""
    with PREVIOUS.open(newline='') as f:
        rows = list(csv.DictReader(f))
    values = {}
    for name in NAMES:
        original = name == 'author'
        selected = [x for x in rows if x['model'] == (NAMES[1] if original else name)]
        np.testing.assert_allclose([float(r['delta']) for r in selected], DELTA, rtol=0, atol=1e-14)
        values[name] = np.array([[[float(x[net+'_'+metric+('_ref' if original else '')])
                                   for net in ('single', 'ensemble')] for x in selected]
                                 for metric in ('rmse', 'variance')])
    return values


def moments(blocks):
    """Each 100-row block holds the residual mean and second moment for both models."""
    if blocks.shape != (40, 2, 2, 100) or not np.isfinite(blocks).all():
        raise ValueError('Expected 100 paired blocks at each of 40 detunings')
    if np.any(blocks[:, 1] < blocks[:, 0]**2-1e-12):
        raise ValueError('Impossible error moments')
    return blocks.mean(axis=-1).transpose(1, 0, 2)


def scores(blocks):
    bias, mse = moments(blocks)
    return np.stack([np.sqrt(mse+1e-8), mse-bias**2])


def paired_intervals(arrays, repeats=REPEATS):
    """Resample the same blocks for all predictors, separately within each detuning."""
    rng = np.random.default_rng(BOOT_SEED)
    gaps = np.zeros((len(arrays), repeats))
    for k in range(40):
        idx = rng.integers(100, size=(repeats, 100))
        for j, blocks in enumerate(arrays):
            mse = blocks[k, 1][:, idx].mean(axis=-1)
            single, ensemble = np.sqrt(mse+1e-8)
            gaps[j] += (ensemble-single)/40
    return np.quantile(gaps, [.025, .975], axis=1).T


def summarize(values):
    err, var = values
    return dict(rmse=err.mean(0).tolist(), variance=var.mean(0).tolist(),
                rmse_gap=float((err[:, 1]-err[:, 0]).mean()),
                variance_gap=float((var[:, 1]-var[:, 0]).mean()),
                lower_rmse=int(np.sum(err[:, 1] < err[:, 0])),
                lower_variance=int(np.sum(var[:, 1] < var[:, 0])),
                below_noise=np.sum(err < .52, axis=0).tolist())


def decomposition(blocks):
    """Post-hoc differences in mean squared error, averaged over detunings."""
    bias, mse = moments(blocks)
    gap = {}
    for name, values in (('bias_squared', bias**2), ('variance', mse-bias**2), ('mse', mse)):
        gap[name] = float((values[:, 1]-values[:, 0]).mean())
    return gap


def run(archive, output):
    reference = json.loads(PLAN.read_text())['author_test_rmse']
    logged = np.array([reference['single'], reference['ensemble']])
    with np.load(archive/'blocks.npz', allow_pickle=False) as data:
        if set(data.files) != set(NAMES):
            raise ValueError('One released pair and all three retrained pairs are required')
        arrays = [data[k] for k in NAMES]
    values = [scores(a) for a in arrays]
    bounds = paired_intervals(arrays)
    old = old_metrics()
    groups = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['model','detuning','metric','original_single','original_ensemble',
                         'new_single','new_ensemble','change_single','change_ensemble','new_gap'])
        for name, new, blocks, interval in zip(NAMES, values, arrays, bounds, strict=True):
            previous, now = summarize(old[name]), summarize(new)
            delta = new[0].mean(0)-logged
            groups[name] = dict(previous=previous, fresh=now, paired_rmse_gap_ci95=interval.tolist(),
                                posthoc_mse_gaps=decomposition(blocks),
                                minus_logged=delta.tolist(), within_logged=(abs(delta) <= .005).tolist())
            for i, metric in enumerate(('rmse', 'variance')):
                for x, a, b in zip(DELTA, old[name][i], new[i], strict=True):
                    writer.writerow([name, x, metric, *a, *b, *(b-a), b[1]-b[0]])
    record = dict(logged_rmse=logged.tolist(), bootstrap_seed=BOOT_SEED, repeats=REPEATS,
                  independent_test_trajectories=400000, groups=groups)
    output.write_text(json.dumps(record, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.archive, args.output)
