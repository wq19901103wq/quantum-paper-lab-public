"""Plot training repeats under Eq. (8) separately from the actual Fig. 5c coordinates."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter
import numpy as np

from sivak_seeds import DISTANCES, OUTPUT


def plot(folder, batch=None):
    with (folder/'fits.csv').open() as stream:
        fits = {(r['method'], r['source']): r for r in csv.DictReader(stream)
                if r.get('batch') == batch and r.get('window', 'selected') == 'selected'}
    with (folder/'centres.csv').open() as stream:
        rows = [r for r in csv.DictReader(stream) if r.get('batch') == batch and r['included'] == 'True']
    epochs = sorted({int(r['epoch']) for r in rows})
    if len(epochs) < 5:
        raise ValueError('Too few common epochs')

    def value(method, source, key):
        return float(fits[method, source][key])

    for name in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Microsoft YaHei'):
        if name in font_manager.get_font_names():
            plt.rcParams['font.family'] = [name]
            break
    ink, muted, old, new, local = '#142f48', '#4b667a', '#b25319', '#2b67b4', '#007a6b'
    plt.rcParams.update({'font.size': 10, 'text.color': ink, 'axes.labelcolor': ink,
                         'xtick.color': muted, 'ytick.color': muted, 'axes.edgecolor': '#bccbd6',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.2, 5.6), width_ratios=[1.12, 1, 1])
    fig.subplots_adjust(left=.07, bottom=.305, right=.974, top=.726, wspace=.31)
    fig.text(.03, .912, '局部电路相近时，扩大纠错系统对学习速度有什么影响？', fontsize=17, weight=600)
    label = '合并参照' if batch == 'pooled' else '原参照'
    fig.text(.03, .85, f'{label}    /    每门 30 个控制量    /    每个码距 4 个训练种子 × 2 套门灵敏度    /    '
             f'第 {epochs[0]}–{epochs[-1]} 轮，共 {len(epochs)} 个共同观测时刻', color=muted)
    for ax in (a, b, c):
        ax.grid(axis='y', color='#dce5ed')
        ax.set_axisbelow(True)
    a.set_title('式 (8)    每轮消除的剩余差距比例', loc='left', pad=24, weight=600)
    paper, joint = [value('caption', s, 'change') for s in ('reference', 'all')]
    a.text(0, 1.04, f'码距 13 → 15    图 5b 重算 {paper:+.2%}    本地 {joint:+.2%}',
           transform=a.transAxes, color=muted)
    for i, d in enumerate(DISTANCES):
        ref, avg = [value('caption', s, f'd{d}') for s in ('reference', 'all')]
        a.hlines(ref, i-.36, i+.36, colors=ink, linestyles='--', lw=1.6,
                 label='图 5b 重算' if not i else None)
        for r, offset in enumerate((-.27, -.14, .14, .27), 1):
            a.scatter(i+offset, value('caption', f'r{r}', f'd{d}'), s=51, zorder=3,
                      color=old if r <= 2 else new, edgecolors='white', lw=.7,
                      label={1: '原有种子', 3: '新增种子'}.get(r) if not i else None)
        a.scatter(i, avg, marker='D', color=local, s=52, edgecolors='white', lw=.7,
                  zorder=4, label='本地均值' if not i else None)
    a.set(xticks=[0, 1], xticklabels=[f'码距 {d}' for d in DISTANCES], xlim=(-.5, 1.5))
    a.margins(y=.12)
    a.yaxis.set_major_formatter(PercentFormatter(100, decimals=2))
    a.legend(ncol=2, loc='upper center', bbox_to_anchor=(.5, -.13), frameon=False, handletextpad=.4)

    c.sharex(b)
    c.sharey(b)
    b.set_ylabel(r'$-100\,\mathrm{d}(1/q)/\mathrm{d}t$')
    for ax, d in zip((b, c), DISTANCES):
        ax.set_title(f'图 5c    码距 {d}', loc='left', pad=24, weight=600)
        ref, avg = [value('reciprocal', s, f'd{d}') for s in ('reference', 'all')]
        ax.text(0, 1.04, f'散点斜率 {ref:.4f}    本地平均斜率 {avg:.4f}',
                transform=ax.transAxes, color=muted)
        ax.axhline(0, lw=.7, color='#8499a9')
        ax.set_xlabel(r'$1/q-1$')
        for is_paper, color, slope in [(False, local, avg), (True, ink, ref)]:
            x, y = np.asarray([(float(r['rx']), float(r['ry'])) for r in rows
                               if int(r['d']) == d and (r['run'] == 'paper') == is_paper]).T
            ax.scatter(x, y, s=23 if is_paper else 19, marker='D' if is_paper else 'o',
                       color=color, alpha=1 if is_paper else .34, linewidths=0, zorder=3,
                       label='原图散点' if is_paper else '本地观测')
            ax.plot([0, max(x)], [0, max(x)*slope], '--' if is_paper else '-', color=color,
                    lw=1.8, label='原图拟合' if is_paper else '本地均值')
    b.set_xlim(left=0)
    b.legend(ncol=4, loc='upper center', bbox_to_anchor=(1.15, -.21), frameon=False,
             handletextpad=.45, columnspacing=1.6)
    fig.text(.03, .084, '左图每个圆点是同一训练种子在两套门灵敏度下的均值。两个码距分别抽取训练种子。', color=muted)
    fig.text(.03, .04, '右图按图 5c 散点的倒数坐标绘制。实线取各条本地轨迹过原点拟合的斜率均值，与左图的收敛系数分开比较。', color=muted)
    fig.savefig(folder/'seeds.png', dpi=165)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    plot(parser.parse_args().output)
