"""Fig. 5c, d13 to d15. Overlapping windows describe sensitivity, not independent runs."""
import argparse
import csv
from pathlib import Path

import numpy as np

from sivak_matched import DISTANCES
from sivak_scaling import write_csv
from sivak_seeds_analysis import EXTENDED, RUNS, aligned, estimates, paper_data
from sivak_size_analysis import TIMES

METHODS = {'caption': 'eq8', 'reciprocal': 'fig5c', 'log_gap': 'eq9'}


def observations(path):
    """Use one pooled ideal per distance and the individual shot budget at every epoch."""
    policy = np.full((len(RUNS), len(DISTANCES), len(EXTENDED), 2), -1, dtype=int)
    ideal = np.full((len(DISTANCES), 2), -1, dtype=int)
    with path.open(newline='') as stream:
        for r in csv.DictReader(stream):
            if r['batch'] not in ('pooled', 'fixed'):
                continue
            j, t = DISTANCES.index(int(r['d'])), int(r['epoch'])
            if r['batch'] == 'pooled':
                if r['run'] != 'ideal' or t != -1:
                    raise ValueError('Expected pooled ideal observations at epoch -1')
                cell = ideal[j]
            else:
                cell = policy[RUNS.index(r['run']), j, EXTENDED.index(t)]
            k, n = int(r['failures']), int(r['shots'])
            if cell[0] != -1 or not 0 <= 2*k < n:
                raise ValueError(f"Duplicate or invalid observation: {r['run']}, d={r['d']}, t={t}")
            cell[:] = k, n
    if (policy < 0).any() or (ideal < 0).any():
        raise ValueError('Incomplete matched counts')
    return policy[..., 0], policy[..., 1], ideal[:, 0], ideal[:, 1]


def windows(path):
    paper, scatter = paper_data(DISTANCES)
    q, _, common = aligned(observations(path), paper, DISTANCES)
    if not common.all():
        raise ValueError(f'Missing common centres at {TIMES[~common[0, 0]].tolist()}')
    rows = []
    for size in range(len(TIMES), 4, -1):
        for first in range(len(TIMES)-size+1):
            start, end = TIMES[first], TIMES[first+size-1]
            mask = common & (TIMES >= start) & (TIMES <= end)
            row = dict(start=start, end=end, centres=size,
                       role='primary' if size == len(TIMES) else 'overlapping_descriptive')
            for method, label in METHODS.items():
                fits = estimates(q, mask, method, scatter)
                for key, source in [('reference', 'paper'), ('all', 'local')]:
                    _, d13, d15 = fits[key]
                    row[f'{label}_{source}_pct'] = 100*(d15/d13-1)
            rows.append(row)
    return rows


def plot(rows, path):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.font_manager import get_font_names
    from matplotlib.patches import Rectangle

    font = next((f for f in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB',
                             'Microsoft YaHei') if f in get_font_names()), 'sans-serif')
    ink, muted = '#18364b', '#496376'
    cmap = LinearSegmentedColormap.from_list('speed', ['#70b9dc', '#f4f6f7', '#f3aa6c'])
    plt.rcParams.update({'font.family': font, 'text.color': ink, 'axes.labelcolor': muted,
                         'xtick.color': muted, 'ytick.color': muted})
    starts, ends = TIMES[:-4].tolist(), TIMES[4:].tolist()
    fig, axes = plt.subplots(2, 3, figsize=(14, 10.6))
    fig.subplots_adjust(left=.072, right=.98, top=.843, bottom=.116, hspace=.23, wspace=.15)
    fig.text(.04, .942, '码距 13 增至 15，学习速度变化对拟合区间有多敏感？', fontsize=19, weight=600)
    fig.text(.04, .897, '横轴为起始轮，纵轴为结束轮。格内为相对变化（%），蓝色为减慢，橙色为加快。'
             '深框标出预定的第 220–330 轮。', fontsize=12, color=muted)
    for i, (source, name) in enumerate([('paper', '论文原图'), ('local', '本地仿真')]):
        for j, (label, title) in enumerate([('eq8', '式 (8)   收敛系数'),
                                             ('fig5c', '图 5c   倒数坐标斜率'),
                                             ('eq9', '式 (9)   指数拟合')]):
            ax = axes[i, j]
            grid = np.full((len(ends), len(starts)), np.nan)
            for r in rows:
                x, y = starts.index(r['start']), ends.index(r['end'])
                v = r[f'{label}_{source}_pct']
                grid[y, x] = v
                ax.text(x, y, f'{v:+.1f}', ha='center', va='center', fontsize=9)
                if r['role'] == 'primary':
                    ax.add_patch(Rectangle((x-.5, y-.5), 1, 1, fill=False, lw=2, ec=ink,
                                           clip_on=False))
            ax.imshow(grid, cmap=cmap, origin='lower', vmin=-15, vmax=15)
            ax.set_xticks(range(len(starts)), starts)
            ax.set_yticks(range(len(ends)), ends)
            ax.tick_params(length=0)
            ax.spines[:].set_visible(False)
            if i == 0:
                ax.set_title(title, fontsize=13, weight=600, pad=10)
            if j == 0:
                ax.set_ylabel(name, fontsize=14, weight=600, labelpad=12)
    fig.text(.04, .051, '各窗口每 10 轮取一个中心，至少取 5 个。36 个窗口共用观测，只描述选取区间的影响。'
             '颜色在 ±15% 饱和，格内保留实际数值。', color=muted, fontsize=11)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--counts', type=Path, help='Input counts (default: OUTPUT/counts.csv)')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args(argv)
    rows = windows(args.counts or args.output/'counts.csv')
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output/'windows.csv', rows)
    if args.plot:
        plot(rows, args.output/'windows.png')


if __name__ == '__main__':
    main()
