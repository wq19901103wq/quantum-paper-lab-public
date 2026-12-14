"""Side-by-side Fig. 5c scatter, Eq. (8) speeds and separate uncertainty sources."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter

from sivak_matched import DISTANCES, OUTPUT
from sivak_precision_analysis import METRICS

INK, MUTED, GREEN, OCHRE, BLUE = '#142f48', '#496376', '#007f72', '#b65312', '#3269aa'


def plot(folder):
    def read(name):
        with (folder/f'{name}.csv').open() as stream:
            return list(csv.DictReader(stream))

    fits = {(r['batch'], r['method'], r['source']): r for r in read('fits')
            if r['window'] == 'selected'}
    bands = {(r['batch'], r['noise'], r['metric']): (float(r['low']), float(r['high']))
             for r in read('sampling') if r['method'] == 'caption'}
    centres = [r for r in read('centres') if r['batch'] == 'pooled' and r['included'] == 'True']
    times = sorted({int(r['epoch']) for r in centres})
    if len(times) < 5:
        raise ValueError('Too few common epochs')

    def value(key, source='all', batch='pooled', method='caption'):
        return float(fits[batch, method, source][key])

    for name in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Microsoft YaHei'):
        if name in font_manager.get_font_names():
            plt.rcParams['font.family'] = [name]
            break
    plt.rcParams.update({'font.size': 10.5, 'text.color': INK, 'axes.labelcolor': INK,
                         'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.edgecolor': '#bbcbd3',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, grid = plt.subplots(2, 3, figsize=(14, 9.1))
    fig.subplots_adjust(left=.075, bottom=.18, right=.973, top=.795, hspace=.84, wspace=.31)
    fig.text(.035, .932, '局部电路相近时，码距增大会改变学习速度吗？', fontsize=20, weight=600)
    fig.text(.035, .884, f'每门 30 个控制量    /    各码距 4 个训练种子 × 2 套门灵敏度    /    '
             f'合并理想参照    /    第 {times[0]}–{times[-1]} 轮，共 {len(times)} 个共同观测时刻',
             fontsize=11.5, color=MUTED)
    for ax in grid.flat:
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#dfe6ec', lw=.8)

    left = grid[0, 0]
    for ax, d in zip(grid[0], DISTANCES):
        if ax is not left:
            ax.sharex(left)
            ax.sharey(left)
        ref, avg = [value(f'd{d}', s, method='reciprocal') for s in ('reference', 'all')]
        ax.set_title(f'图 5c     码距 {d}', loc='left', pad=23, weight=600)
        ax.text(0, 1.04, f'斜率    原图 {ref:.4f}    本地 {avg:.4f}', transform=ax.transAxes, color=MUTED)
        ax.axhline(0, lw=.8, color='#8499a9')
        ax.set_xlabel(r'$1/q-1$')
        for paper, color, slope in [(False, GREEN, avg), (True, INK, ref)]:
            x, y = zip(*[(float(r['rx']), float(r['ry'])) for r in centres
                         if int(r['d']) == d and (r['run'] == 'paper') == paper])
            ax.scatter(x, y, s=23, marker='D' if paper else 'o', color=color, linewidths=0,
                       alpha=1 if paper else .35, zorder=3, label='原图散点' if paper else '本地观测')
            ax.plot([0, max(x)], [0, max(x)*slope], '--' if paper else '-', color=color,
                    lw=1.8, label='原图拟合' if paper else '本地平均斜率')
    left.set_xlim(left=0)
    left.set_ylabel(r'$-100\,\mathrm{d}(1/q)/\mathrm{d}t$')
    grid[0, 1].legend(ncol=4, loc='upper center', bbox_to_anchor=(.5, -.245), frameon=False,
                      handletextpad=.45, columnspacing=1.9)

    a, b, c = grid[1]
    a.set_title('式 (8)     每轮消除的剩余差距', loc='left', pad=14, weight=600)
    for i, d in enumerate(DISTANCES):
        key = f'd{d}'
        a.hlines(value(key, 'reference'), i-.36, i+.36, colors=INK, linestyles='--', lw=1.7,
                 label='图 5b 重算' if not i else None)
        for r, shift in enumerate((-.29, -.15, .15, .29), 1):
            a.scatter(i+shift, value(key, f'r{r}'), s=43, color=BLUE, edgecolors='white', lw=.6,
                      label='各种子' if i == 0 and r == 1 else None, zorder=3)
        a.scatter(i, value(key), marker='D', s=59, color=GREEN, edgecolors='white', lw=.6,
                  label='本地均值' if not i else None, zorder=4)
    a.yaxis.set_major_formatter(PercentFormatter(100, decimals=2))
    a.set(xticks=range(3), xticklabels=[f'码距 {d}' for d in DISTANCES], xlim=(-.49, 2.49))
    a.margins(y=.14)
    a.legend(ncol=3, loc='upper center', bbox_to_anchor=(.5, -.13), frameon=False,
             handletextpad=.28, columnspacing=.7)

    b.set_title('式 (8)     各码距间的速度变化', loc='left', pad=14, weight=600)
    endpoints = ('ideal_only', 'caption', 'all') in fits
    title = '补测前后' if endpoints else '只换理想参照'
    c.set_title(f'码距 13 → 15     {title}', loc='left', pad=14, weight=600)
    for ax in (b, c):
        ax.grid(False)
        ax.grid(axis='x', color='#dfe6ec', lw=.8)
        ax.axvline(0, color='#91a5b2', lw=1.)
        ax.set_ylim(-.55, 2.55)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.margins(x=.12)

    def span(ax, y, key, batch, noise, color, label):
        low, high = bands[batch, noise, key]
        ax.hlines(y, low, high, lw=2.6, color=color, label=label)
        ax.scatter(value(key, batch=batch), y, s=43, color=color, zorder=3,
                   edgecolors='white', linewidths=.7)

    b.set(yticks=range(3), yticklabels=['11 → 13', '11 → 15', '13 → 15'])
    for i, key in enumerate(METRICS[3:]):
        span(b, i+.1, key, 'pooled', 'decoder', GREEN, '测量' if not i else None)
        span(b, i-.1, key, 'pooled', 'training_keys', BLUE, '训练种子' if not i else None)
        b.scatter(value(key, 'reference'), i, color=INK, marker='D', s=38, zorder=4,
                  label='图 5b 重算' if not i else None)
    if endpoints:
        c.set(ylim=(-.55, 3.55), yticks=range(4), yticklabels=['补测前', '仅补理想', '仅补策略', '两者合并'])
        for i, batch in enumerate(('original', 'ideal_only', 'policy_only', 'pooled')):
            span(c, i, METRICS[-1], batch, 'decoder', OCHRE, '重抽理想和策略计数' if not i else None)
    else:
        c.set(yticks=range(3), yticklabels=['旧参照', '新增参照', '合并参照'])
        for i, batch in enumerate(('original', 'repeat', 'pooled')):
            span(c, i, METRICS[-1], batch, 'ideal', OCHRE, '仅重抽理想计数' if not i else None)
    for ax in (b, c):
        ax.legend(ncol=3, loc='upper center', bbox_to_anchor=(.5, -.13), frameon=False,
                  handletextpad=.35, columnspacing=.9)
    fig.text(.035, .068, '上排按图 5c 实际散点的倒数坐标绘制。下排按补充材料式 (8) 计算，每个训练种子的速度先对两套门灵敏度取平均。', color=MUTED)
    fig.text(.035, .033, '横线表示重抽样的中央 95% 范围，圆点表示原始估计。测量同时重抽理想与策略计数。训练种子按码距独立重抽，两个范围不能相加。', color=MUTED)
    fig.savefig(folder/'matched.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    plot(parser.parse_args().output)
