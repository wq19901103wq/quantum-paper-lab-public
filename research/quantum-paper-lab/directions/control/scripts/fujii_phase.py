"""Compare lag-15 phase portraits in Fujii & Nakajima v2 Fig. 4c, without phase alignment."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import zlib

import numpy as np
from scipy.spatial import cKDTree

from fujii_mg import CASES, TRAIN, TEST, nmse

RESULTS = Path(__file__).resolve().parents[1] / 'results'
ARCHIVE = RESULTS / 'fujii-mg-20261220'
REFERENCE = RESULTS / 'fujii-phase-20261222' / 'reference.csv'
FIGURE_SHA = '82161f7870ad3a1cabd8741295e7b9cefd6ea99b51961f0152830016969b635d'
# PDF stroke numbers (zero based): tick marks, data, expected number of vertices.
PANELS = {'16_target': (11, 11, 2002), '16_1': (8, 9, 2002), '16_2': (0, 1, 2000),
          '17_target': (23, 24, 2001), '17_1': (21, 22, 1999), '17_2': (18, 19, 1999),
          '17_3': (15, 16, 2001), '17_4': (12, 13, 2001)}
MARGIN = .005


def extract(pdf, destination):
    """Read the pinned source figure's first Flate stream; no PDF viewer required."""
    raw = Path(pdf).read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIGURE_SHA:
        raise ValueError('Expected figure3.pdf from arXiv:1602.08159v2')
    stream = zlib.decompress(raw.split(b'stream\n', 1)[1]).decode('latin1')
    strokes = ' '.join(stream.split()).split(' S ')

    def vertices(index):
        return np.array(re.findall(r'([\d.]+) ([\d.]+) [ml]\b', strokes[index]), dtype=float)

    with destination.open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['panel', 'x', 'y'])
        for name, (axes, data, size) in PANELS.items():
            # The last eight strokes are four pairs of opposite ticks (1,0 on each axis).
            tick = vertices(axes)[-16::2]
            x, y = tick[:4, 0], tick[4:, 1]
            if not (np.array_equal(x[::2], x[1::2]) and np.array_equal(y[::2], y[1::2])):
                raise ValueError('Unpaired axis ticks')
            span = np.array([x[0]-x[2], y[0]-y[2]])
            points = vertices(data)
            if name == '16_target':
                points = points[4:-20]  # same stroke includes both frames and ticks
            if len(points) != size or not np.all((38 < span) & (span < 39)):
                raise ValueError(f'Unexpected panel geometry: {name}')
            for u, v in (points - [x[2], y[2]]) / span:
                writer.writerow([name, f'{u:.9f}', f'{v:.9f}'])


def reference(path):
    """Keep all exported vertices, including overlaps at PDF path boundaries."""
    points = {k: [] for k in PANELS}
    with path.open(newline='') as f:
        for row in csv.DictReader(f):
            points[row['panel']].append((float(row['x']), float(row['y'])))
    for k, (_, _, n) in PANELS.items():
        xy = np.asarray(points[k])
        if xy.shape != (n, 2) or not np.isfinite(xy).all():
            raise ValueError(f'Incomplete panel {k}')
        points[k] = xy
    return points


def phase(series):
    """Use each lag-15 pair once, with no wraparound or amplitude rescaling."""
    a = np.asarray(series)
    if a.ndim != 1 or len(a) <= 15 or not np.isfinite(a).all():
        raise ValueError('Invalid series')
    return np.column_stack([a[:-15], a[15:]])


def distance(output, target):
    """Separate unsupported generated points from parts of the target that were missed."""
    def directed(a, b):
        d = cKDTree(b).query(a)[0]
        return float(np.quantile(d, .95)), float(d.max())
    extra, worst_extra = directed(output, target)
    missed, worst_missed = directed(target, output)
    return dict(extra=extra, missed=missed, D=max(extra, missed),
                worst_extra=worst_extra, worst_missed=worst_missed)


def compare(archive, ref):
    """Cross-check Table II inputs before evaluating each archived closed loop."""
    traj = np.genfromtxt(archive/'trajectories.csv', names=True, delimiter=',')
    if not np.array_equal(traj['step'], np.arange(TRAIN+1, TRAIN+TEST+1)):
        raise ValueError('Expected steps 10001 through 12000')
    old = json.loads((archive/'metrics.json').read_text())['cases']
    rows, charts = [], []
    for (delay, case, n, tau, sigma, paper, _), rec in zip(CASES, old, strict=True):
        key = f'{delay}_{case}'
        truth, pred = [traj[f'mg{key}_{k}'] for k in ('target', 'output')]
        inputs = np.r_[rec['last_readout'], pred[:-1]]
        count = int(np.count_nonzero((inputs < 0) | (inputs > 1)))
        score = float(nmse(pred - truth, truth))
        if ((delay, case, n, tau, sigma, paper, count) != tuple(rec[k] for k in
                ('delay','case','qubits','tau','sigma','paper','projections'))
                or not np.isclose(score, rec['nmse'], rtol=0., atol=1e-12)):
            raise ValueError(f'Archive mismatch: {key}')
        target, sim = phase(truth), phase(pred)
        original = ref[f'{delay}_target']
        a, b = distance(ref[key], original), distance(sim, target)
        delta = b['D']-a['D']
        rows.append(dict(delay=delay, case=case, qubits=n, projections=count,
                         paper_nmse=paper, local_nmse=score, nmse_delta=score-paper,
                         figure=a, local=b, delta=delta, targets=distance(target, original),
                         within_margin=delta <= MARGIN, comparable=count == 0))
        charts.append(((original, ref[key]), (target, sim)))
    return rows, charts


def plot(rows, charts, dest):
    """Draw all panels at one scale, retaining both missing and additional branches."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, grid = plt.subplots(3, 4, figsize=(12, 10))
    fig.subplots_adjust(top=.855, left=.045, right=.98, bottom=.065, wspace=.19, hspace=.34)
    fig.suptitle('Mackey–Glass  /  Autonomous phase portraits', x=.046,
                 y=.973, ha='left', fontsize=19, weight='bold', color='#112841')
    fig.text(.047,.912,'Lag 15     •     D = bidirectional 95th-percentile nearest distance'
             '     •     * projected feedback', fontsize=10, color='#42546a')
    fig.text(.705,.948,'●  Target', color='#44546a', fontsize=11)
    fig.text(.81,.948,'●  Output', color='#ba4c15', fontsize=11)
    # Use a common plotting window that includes even out-of-domain predictions.
    curves = [a for pair in charts for panels in pair for a in panels]
    limits = (min(-.1, min(a.min() for a in curves)-.02),
              max(1.1, max(a.max() for a in curves)+.02))
    for i, (row, pair) in enumerate(zip(rows, charts, strict=True)):
        for j, (target, out) in enumerate(pair):
            ax = grid.flat[2*i+j]
            ax.scatter(*target.T, s=2.8, color='#44546a', alpha=.6, linewidths=0)
            ax.scatter(*out.T, s=1.35, color='#d5530e', alpha=.7, linewidths=0)
            name = 'Fig. 4c' if not j else 'Local' + (' *' if row['projections'] else '')
            d = row['local' if j else 'figure']['D']
            ax.set_title(f"MG {row['delay']} · {row['case']}    {name}    D {d:.3f}",
                         color='#18364d', fontsize=10)
            ax.set(xlim=limits, ylim=limits, xticks=[0,.5,1], yticks=[0,.5,1], aspect='equal')
            ax.tick_params(labelsize=8, colors='#596a7b', length=2)
            for spine in ax.spines.values():
                spine.set_color('#bccad6')
    fig.supxlabel(r'$y_k$', y=.011)
    fig.supylabel(r'$y_{k+15}$', x=.003, y=.46)
    fig.savefig(dest, dpi=112)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--figure', type=Path, help='Optional original figure3.pdf to re-extract vertices')
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    source = REFERENCE
    if args.figure:
        source = args.output.with_name('reference.csv')
        extract(args.figure, source)
    cases, charts = compare(ARCHIVE, reference(source))
    plot(cases, charts, args.output.with_name('comparison.png'))
    args.output.write_text(json.dumps(dict(lag=15, pairs=TEST-15, margin=MARGIN, cases=cases),
                                      allow_nan=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
