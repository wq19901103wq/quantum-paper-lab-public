"""Read paper markers and compare per-batch arithmetic mean inference times."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, median, stdev

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image

COLORS = {'int8': (44, 160, 44), 'abc': (255, 127, 14), 'nuts': (31, 119, 180)}
PAPER_SHA = '20fade1724cefb7f375b1125e14e6b51edc7a305a8b9ae36a087ae4a94d3b339'


def paper_markers(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == PAPER_SHA
    rgb = np.asarray(Image.open(path).convert('RGB'))
    x_pixels = [334, 503, 673, 842, 1011, 1180, 1349, 1518, 1687]
    ticks = np.flatnonzero((rgb[:, 256] < 90).all(axis=1))
    ticks = [int(np.median(group)) for group in np.split(ticks, np.where(np.diff(ticks) > 1)[0]+1)]
    assert ticks == [123, 344, 565, 786, 1007]  # major ticks from 100 to 0.01 s
    points = {}
    for method, color in COLORS.items():
        centers = []
        for x in x_pixels:
            ys = np.where((rgb[:1120, x] == color).all(axis=1))[0]
            assert ys[-1] - ys[0] == 28
            centers.append(float(ys[0] + ys[-1]) / 2)
        points[method] = centers
    return dict(x_pixels=x_pixels, y_pixels=points, major_tick_y=ticks,
                major_tick_seconds=[100, 10, 1, 0.1, 0.01], pixels_per_decade=221)


def plot(rows, dest):
    colors = dict(int8='#077b54', abc='#b65b0a', nuts='#2366a1')
    n = [r['n'] for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 5.0))
    for method, color in colors.items():
        for name, ls, marker in [('paper', '--', 'none'), ('local', '-', color)]:
            style = dict(linestyle=ls, marker='o', markerfacecolor=marker, markersize=4.5,
                         color=color, linewidth=1.7)
            axes[0].plot(n, [r[f'{name}_{method}_s'] for r in rows], **style)
            if method != 'int8':
                axes[1].plot(n, [r[f'{name}_{method}_over_int8'] for r in rows], **style)
    for ax, title, unit in zip(axes, ['Mean inference time', 'Speedup of the INT8 ensemble'],
                               ['Wall-clock time per batch (s)', 'Bayesian time / INT8 time (×)']):
        ax.set(xlabel='Trajectories per batch', ylabel=unit, xticks=n, yscale='log')
        ax.set_title(title, loc='left', fontweight='bold')
        ax.grid(axis='y', alpha=0.2)
        ax.spines[['top', 'right']].set_visible(False)
    labels = dict(int8='INT8 ensemble', abc='ABC', nuts='NUTS (HMC)')
    handles = [Line2D([], [], color=color, linewidth=2.5, label=labels[method])
               for method, color in colors.items()]
    handles.extend([Line2D([], [], color='#444444', ls='--', marker='o', mfc='white',
                           label='Paper (digitized)'),
                    Line2D([], [], color='#444444', marker='o', label='Local (20 runs)')])
    fig.legend(handles=handles, loc='lower center', ncol=5, frameon=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1), w_pad=3.0)
    fig.savefig(dest, dpi=190)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    args = parser.parse_args()
    markers = paper_markers(args.result / 'paper-fig12b.png')
    raw, identities = {}, {}
    for method in COLORS:
        raw[method] = [json.loads(s) for s in (args.result / f'{method}-times.jsonl').read_text().splitlines()]
        assert [(r['n'], r['rep']) for r in raw[method]] == [(n, k) for n in range(1, 10)
                                                             for k in range(1, 21)]
        assert all(np.isfinite(r['seconds']) and r['seconds'] > 0 for r in raw[method])
        identities[method] = json.loads((args.result / f'{method}-environment.json').read_text())
    for key in ('test', 'labels', 'first_nine', 'notebook', 'platform', 'python',
                'environment', 'packages', 'torch_threads'):
        assert all(i[key] == identities['int8'][key] for i in identities.values())
    rows, dispersion = [], []
    for n in range(1, 10):
        row = {'n': n}
        for method in COLORS:
            values = [r['seconds'] for r in raw[method] if r['n'] == n]
            y = markers['y_pixels'][method][n-1]
            paper_time = 10 ** ((565 - y) / markers['pixels_per_decade'])
            row[f'paper_{method}_s'] = paper_time
            row[f'local_{method}_s'] = mean(values)
            row[f'difference_{method}_s'] = mean(values) - paper_time
            dispersion.append(dict(n=n, method=method, samples=len(values), median_s=median(values),
                                   min_s=min(values), max_s=max(values), sample_sd_s=stdev(values)))
        for method in ('abc', 'nuts'):
            for source in ('paper', 'local'):
                row[f'{source}_{method}_over_int8'] = row[f'{source}_{method}_s'] / row[f'{source}_int8_s']
            row[f'difference_{method}_over_int8'] = row[f'local_{method}_over_int8'] - row[f'paper_{method}_over_int8']
        rows.append(row)
    with (args.result / 'points.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    metrics = dict(metric='Arithmetic mean of 20 full batch calls in seconds. Ratios divide the two means.',
                   difference='Local minus paper, s for time, multiplicative-factor units for speedup',
                   paper_figure_sha256=PAPER_SHA, digitization=markers, points=rows, local_dispersion=dispersion)
    (args.result / 'metrics.json').write_text(json.dumps(metrics, indent=2) + '\n')
    plot(rows, args.result / 'comparison.png')


if __name__ == '__main__':
    main()
