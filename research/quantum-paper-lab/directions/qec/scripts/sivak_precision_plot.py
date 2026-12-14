"""Plot Eq. (8) with decoder-only intervals on both sampling grids."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter
import numpy as np

from sivak_precision import BLOCKS, OUTPUT
from sivak_scaling import read


def plot(folder):
    rows = read(folder, 'fits')
    fits = rows[rows.method == 'caption']
    rows = read(folder, 'sampling')
    bands = rows[(rows.method == 'caption') & (rows.noise == 'both') & (rows.source == 'AB')]

    def point(scope, metric):
        f = fits[(fits.scope == scope) & (fits.metric == metric)]
        b = bands[(bands.scope == scope) & (bands.metric == metric)]
        if len(f) != 1 or len(b) != 1:
            raise ValueError(f'Missing or duplicate result for {scope} {metric}')
        return f[0], b[0]

    for name in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Microsoft YaHei'):
        if name in font_manager.get_font_names():
            plt.rcParams['font.family'] = [name]
            break
    ink, muted, old, joint, fresh = '#15314a', '#4e657a', '#ae531e', '#00786d', '#2363ac'
    plt.rcParams.update({'font.size': 10, 'text.color': ink, 'axes.labelcolor': ink,
                         'xtick.color': ink, 'ytick.color': ink, 'axes.edgecolor': '#b5c4d2',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, (a,b) = plt.subplots(1, 2, figsize=(12, 5.15), width_ratios=[1, 1.08])
    fig.subplots_adjust(left=.081, right=.97, bottom=.285, top=.745, wspace=.38)
    fig.text(.028, .903, '图 5c    局部电路结构相近时，码距增大会让学习变慢吗？', fontsize=17, weight=600)
    fig.text(.029, .831, '保留整套纠错电路    /    每门 30 个控制量    /    三个码距共用原来的 12 条训练轨迹，另取独立样本解码', color=muted)
    a.set_title('每轮消除的剩余差距比例  100γ', loc='left', pad=12, weight=600)
    b.set_title('码距 15 相对码距 13 的速度变化', loc='left', pad=12, weight=600)
    for axis, direction in ((a,'y'), (b,'x')):
        axis.grid(axis=direction, color='#dce5ed')
        axis.set_axisbelow(True)
    for pos, d in enumerate(BLOCKS):
        for offset, scope, label, color in ((-.16,'old','补测前',old), (.16,'combined','合并后',joint)):
            f, band = point(scope, f'd{d}')
            a.vlines(pos+offset, band.low, band.high, color=color, lw=2.8, alpha=.68)
            a.scatter(pos+offset, f.AB, color=color, s=42, label=label if not pos else None)
        a.scatter(pos, f.paper, color=ink, marker='D', s=37, label='原图重算' if not pos else None)
    a.set(xticks=np.arange(len(BLOCKS)), xticklabels=[f'码距 {d}' for d in BLOCKS],
          xlim=(-.5, len(BLOCKS)-.5))
    a.yaxis.set_major_formatter(PercentFormatter(100, decimals=2))
    a.legend(loc='upper center', bbox_to_anchor=(.5, -.15), ncol=3, frameon=False,
             handletextpad=.25, columnspacing=1.3)
    b.axvline(0, color=ink, lw=1)
    b.axhline(1.5, color='#c9d6df', lw=1)
    groups = [('old', '10 轮 · 补测前', old), ('combined', '10 轮 · 合并后', joint),
              ('old20', '20 轮 · 旧样本', old), ('new20', '20 轮 · 新样本', fresh)]
    for i, (scope, _, color) in enumerate(groups):
        if scope not in fits.scope:
            b.text(.5, i, '共同点不足', transform=b.get_yaxis_transform(), ha='center')
            continue
        f, band = point(scope, 'd15_over_d13_minus_1')
        b.hlines(i+.08, band.low, band.high, color=color, lw=3, alpha=.68)
        b.scatter(f.AB, i+.08, color=color, s=46, zorder=3)
        b.scatter(f.paper, i-.15, color=ink, marker='D', s=32, zorder=3)
        b.annotate(f'{f.AB:+.1%}', (band.high, i+.08), (7,0), textcoords='offset points',
                   va='center', color=color, weight=600)
    lo, hi = b.get_xlim()
    b.set(yticks=range(4), yticklabels=[s for _,s,_ in groups], ylim=(3.53,-.55),
          xlim=(lo, hi+.13*(hi-lo)), xlabel='负值表示码距 15 学得更慢')
    b.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    fig.text(.029, .091, '菱形为图 5b 按补充材料式 (8) 重算的结果。圆点为本地均值，线段为只考虑解码抽样的 95% 区间。', color=muted)
    stats = json.loads((folder/'metrics.json').read_text())['comparisons']['new20']['sampling']
    fraction = stats['retained']['both']/stats['draws']
    fig.text(.029, .043, f'左图间隔 10 轮。右图下两行间隔 20 轮，原图也按相同轮次重算。新样本单独拟合时仅 {fraction:.2%} 的重采样有足够的点。', color=muted)
    fig.savefig(folder/'precision.png', dpi=165)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    plot(parser.parse_args().output)
