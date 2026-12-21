"""按连续达标点重算失谐带宽。读取既有三能级曲线，不加载网络或重新训练。"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def bands(x, y, threshold=.99):
    """返回所有连续的达标段和其中包含零失谐的段，端点取实际采样点。"""
    x, y = np.asarray(x), np.asarray(y)
    if (x.ndim != 1 or y.shape != x.shape or x.size < 2 or
            not np.all(np.isfinite(x)) or not np.all(np.isfinite(y))):
        raise ValueError("expected two finite sampled curves on one grid")
    dx = np.diff(x)
    if not (np.all(dx > 0) and np.allclose(dx, dx[0])):
        raise ValueError("detuning grid must be uniform and increasing")
    zero = int(np.argmin(np.abs(x)))
    if abs(x[zero]) > dx[0] * 1e-6:
        raise ValueError("zero detuning is missing")
    edges = np.flatnonzero(np.diff(np.r_[False, y > threshold, False]))
    runs, center = [], None
    for start, end in edges.reshape(-1, 2):
        pair = [float(x[start]), float(x[end - 1])]
        runs.append(pair)
        if start <= zero < end:
            center = pair
    return runs, center


def qubit_comparisons(results):
    """两份两能级对照各用自己的网络，复合脉冲沿用训练集选出的种子。"""
    out = {}
    for name in ('robust-grape-full-20261102', 'robust-composite-20261102'):
        folder = results / name
        path = folder / 'curves.npz'
        if 'grape' in name:
            methods = ['neural'] + ['grape_s' + s for s in ('0.01', '0.1', '1', '10', '100')]
        else:
            selected = json.loads((folder / 'metrics.json').read_text())['selected_by_training_loss']
            methods = ['neural_reference'] + [selected[n]['evaluation_key'] for n in ('3', '4', '5')]
        with np.load(path) as data:
            grid = data['delta']
            use = (grid >= -.8-1e-12) & (grid <= 1.1+1e-12)
            np.testing.assert_allclose(grid[use], np.linspace(-.8, 1.1, 381), atol=1e-12, rtol=0)
            rows = {}
            for method in methods:
                c0, cx, cy, cz = data[method + '_coefficients'][use].T
                t = cx**2 + cy**2
                rows[method] = dict(mean_loss=float(np.mean(cz**2 + (c0 - 2**-.5)**2)),
                                    max_abs_cz=float(np.max(abs(cz))),
                                    max_abs_c0_error=float(np.max(abs(c0 - 2**-.5))),
                                    max_abs_single_p1_error=float(np.max(abs(t - .5))),
                                    mean_max_transfer=float(np.mean(4*t*(1-t))))
        out[name] = dict(samples=int(use.sum()), records=rows,
                         curve_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return out


def review(folder):
    """只复核 2026-12-16 的 128 段存档，对加密网格只用已报最大差给出上界。"""
    old = json.loads((folder / 'metrics.json').read_text())
    x = np.arange(-250, 301) / 10  # exact tick indices avoid drift at open endpoints
    lo, hi = old['paper_targets']['robust_window_mhz']
    inside = (x > lo) & (x < hi)
    records = {}
    for method, before in old['records'].items():
        if method == 'qutrit-refined-nn-1024':
            continue
        path = folder / f'curve-{method}.npz'
        with np.load(path) as data:
            np.testing.assert_allclose(data['detuning_mhz'], x, atol=1e-12, rtol=0)
            y = data['max_transfer']
        runs, center = bands(x, y)
        np.testing.assert_allclose([y.mean(), y.min()],
                                   [before['mean_transfer'], before['min_transfer']], atol=1e-12, rtol=0)
        np.testing.assert_allclose([runs[0][0], runs[-1][1]], before['window_99_mhz'], atol=1e-12, rtol=0)
        records[method] = dict(
            window_99_mhz=center, window_width_mhz=None if center is None else round(center[1]-center[0], 1),
            segments_99_mhz=runs, legacy_span_mhz=before['window_99_mhz'],
            at_zero=float(y[x == 0].item()), above_99_inside_paper_band=int(np.sum(y[inside] > .99)),
            mean_transfer=float(y.mean()), min_transfer=float(y.min()), argmin_mhz=float(x[y.argmin()]),
            curve_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    bound = old['records']['qutrit-refined-nn-1024']['max_transfer_diff_128_to_1024']
    upper = records['qutrit-refined-nn']['at_zero'] + bound
    return dict(paper_reproduced=False, source='robust-qutrit-20261216/metrics.json',
                threshold='max_beta_p1 > 0.99', paper_targets=old['paper_targets'],
                paper_band_open_samples=int(inside.sum()), records=records,
                refined_1024_zero_upper_bound=upper, qubit_comparisons=qubit_comparisons(folder.parent))


def plot(folder, report, dest):
    """上图画原始转移率，下图只显示严格超过 99% 的采样段。"""
    from matplotlib import pyplot as plt

    plt.rcParams.update({'font.family': ['Arial Unicode MS', 'PingFang HK', 'DejaVu Sans'],
                         'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#97a7b5', 'text.color': '#21344b'})
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 5.3), sharex=True, height_ratios=(2.2, 1),
                               layout='constrained')
    curves = [('two-level-nn-on-qutrit', '续训前', '#027c77'),
              ('qutrit-refined-nn', '续训后', '#ba4121')]
    for ax in (a, b):
        ax.axvspan(-16.5, 22, color='#eef2f6')
        ax.axvline(0, color='#697888', lw=.9, ls=':')
        ax.tick_params(colors='#21344b', length=0, pad=6)
    a.set_title('同一三能级模型中的双脉冲转移率', loc='left', pad=10)
    a.set(ylabel='最大转移率（%）', ylim=(0, 104), xlim=(-25, 30), yticks=range(0, 101, 20))
    a.axhline(99, color='#4b5c70', ls='--', lw=.9)
    for i, (key, label, color) in enumerate(curves):
        with np.load(folder / ('curve-' + key + '.npz')) as data:
            a.plot(data['detuning_mhz'], data['max_transfer'] * 100, c=color, lw=1.7, label=label)
        for lo, hi in report['records'][key]['segments_99_mhz']:
            b.plot([lo, hi], [1-i]*2, lw=8, color=color, solid_capstyle='butt')
    a.legend(loc='lower center', framealpha=.96, ncol=2)
    y = report['records'][curves[1][0]]['at_zero'] * 100
    a.scatter([0], [y], s=30, c=curves[1][2], zorder=3)
    a.annotate(f'零失谐  {y:.2f}%', (0, y), (1.7, 74), arrowprops={'arrowstyle': '->'})
    b.set_title('超过 99% 的区段    ·    灰底为原文范围（−16.5 至 22 MHz）', loc='left', pad=7)
    b.set(ylim=(-.6, 1.6), yticks=[0, 1], yticklabels=['续训后', '续训前'],
          xticks=range(-25, 31, 5), xlabel='失谐（MHz）')
    fig.savefig(dest, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--plot', type=Path)
    args = parser.parse_args()
    report = review(args.folder)
    if args.plot:
        plot(args.folder, report, args.plot)
    print(json.dumps(report, indent=2, allow_nan=False))
