"""Compare all eight QKeras widths at the same five Sanders SNAP training seeds."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

import snap_precision
from snap_student import SEED

DATA = Path(__file__).resolve().parents[1] / 'results/snap-seeds-20261223'
SEEDS = tuple(range(SEED + 4, SEED + 9))
SPLITS = ('test', 'holdout', 'figure')


def cell(data, seed, bits):
    """在旧批和补训练间按实际种子定位唯一一份结果。"""
    if bits == 4 or seed == SEED + bits:
        offset = seed - SEED - bits
        suffix = f'-repeat{offset}' if offset else ''
        return snap_precision.ROOT / f'bits-{bits}{suffix}'
    return data / f'seed-{seed}-bits-{bits}'


def read(stem, bits, initial):
    """核对验证选轮与量化前向结果，从单角记录重算均值和最大值。"""
    record = json.loads(stem.with_suffix('.json').read_text())
    loss = np.asarray(record['val_loss'])
    if (record['bits'] != bits or record['extra_sign'] or loss.shape != (50,)
            or not np.isfinite(loss).all() or record['best_epoch'] != np.argmin(loss) + 1):
        raise ValueError(f'invalid training record: {stem.name}')
    with np.load(stem.with_suffix('.npz')) as raw:
        np.testing.assert_array_equal(raw['ptq'], initial)
        values = raw['qat']
    if values.shape != (2100,) or not np.all((0 <= values) & (values <= 1)):
        raise ValueError(f'invalid angle scores: {stem.name}')
    row = dict(best_epoch=record['best_epoch'])
    for split, x in zip(SPLITS, np.split(values, [1000, 2000])):
        m = record['qat'][split]
        np.testing.assert_allclose([x.mean(), x.max()], [m['mean'], m['maximum']], atol=1e-14, rtol=0)
        row[split], row[split + '_max'] = float(x.mean()), float(x.max())
    # Secondary definition on the same test angles, after training. Do not
    # transform the mean: the square root is nonlinear.
    row['test_unsquared'] = float((1 - np.sqrt(1 - values[:1000])).mean())
    return row


def summarize(values):
    """先按种子配对再计数。平均曲线和每个种子的判定分开。"""
    if values.shape != (len(SEEDS), 8) or not np.isfinite(values).all():
        raise ValueError('expected a complete five-seed comparison')
    means = values.mean(axis=0)
    match = np.where(np.arange(8) < 3, values > .01, values < .01)
    mean_match = np.where(np.arange(8) < 3, means > .01, means < .01)
    delta = np.diff(values[:, 3:], axis=1)
    ordered = np.all(delta < 0, axis=1)
    return dict(mean=means.tolist(), sd=values.std(axis=0, ddof=1).tolist(),
                threshold_matches=match.sum(axis=0).tolist(), mean_matches=mean_match.tolist(),
                paired_deltas=delta.tolist(), mean_delta=delta.mean(axis=0).tolist(),
                improvements=(delta < 0).sum(axis=0).tolist(),
                mean_decreases=bool(np.all(np.diff(means[3:]) < 0)),
                ordered_seeds=[s for s, ok in zip(SEEDS, ordered) if ok],
                all_conditions_seeds=[s for s, ok in zip(SEEDS, ordered & match.all(axis=1)) if ok])


def score(data, output):
    """按角度、训练种子、位宽逐层汇总，图示近似值只与同网格比较。"""
    initial = {}
    for k in range(1, 9):
        with np.load(snap_precision.ROOT / f'bits-{k}.npz') as f:
            initial[k] = f['ptq']
    rows = []
    for seed in SEEDS:
        for k in range(1, 9):
            stem = cell(data, seed, k)
            rows.append(dict(seed=seed, bits=k, source=stem.name,
                             **read(stem, k, initial[k])))
    stats = {split: summarize(np.array([r[split] for r in rows]).reshape(len(SEEDS), 8))
             for split in (*SPLITS, 'test_unsquared')}
    paper = {str(k): snap_precision.paper_mean(k) for k in snap_precision.PLOT}
    delta = {k: stats['figure']['mean'][int(k)-1]-v for k, v in paper.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('scores.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = dict(seeds=SEEDS, bits=list(range(1, 9)), threshold=.01, splits=stats,
                  paper_grid_approx=paper, grid_delta=delta)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    return rows


def plot(rows, path):
    """左图保留全部位宽，右图放大相邻位宽的同种子差值。"""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    y = np.array([r['test'] for r in rows]).reshape(len(SEEDS), 8)
    diff = np.diff(y[:, 3:], axis=1) * 100
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.6), layout='constrained')
    fig.suptitle('SNAP gate infidelity   /   1,608 parameters, five matched training seeds', weight='bold')
    for ax in (a, b):
        ax.spines[['right', 'top']].set_visible(False)
        ax.grid(axis='y', color='#e0e6ea')
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=7)
    x = np.arange(1, 9)
    a.set_yscale('log')
    a.plot(x, y.T, color='#90b9ce', alpha=.70, lw=1.2)
    a.plot(x, y.mean(axis=0), 'o-', color='#104f70', lw=2.1, label='Five-seed mean')
    a.axhline(.01, ls='--', color='#b74a22', lw=1.6, label='Paper threshold (1%)')
    a.set(xticks=x, xlabel='Total bits', ylabel='Mean test infidelity', title='Each line uses one seed across all widths')
    a.set_yticks([.001, .01, .1, 1])
    a.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    a.legend(frameon=False, loc='upper right')
    b.axhline(0, color='#526172', lw=1)
    for i in range(4):
        v = diff[:, i]
        b.scatter(i+np.linspace(-.17, .17, len(v)), v, color=np.where(v < 0, '#217a83', '#bf5027'), s=40)
        b.hlines(v.mean(), i-.26, i+.26, color='#0d314b', lw=2.3)
    b.set_xticks(range(4), ['4 → 5', '5 → 6', '6 → 7', '7 → 8'])
    b.set(xlabel='Increase in precision (bits)', ylabel='Change in infidelity (percentage points)',
          title='Below zero means lower error at higher precision')
    b.text(.96, .06, 'One dot per seed  /  bar = mean', transform=b.transAxes,
           ha='right', color='#314d60', fontsize=9)
    fig.savefig(path, dpi=155)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DATA)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    rows = score(args.data, args.output)
    if args.plot:
        plot(rows, args.output.with_name('comparison.png'))
