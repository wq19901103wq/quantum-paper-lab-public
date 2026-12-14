"""从相同策略的三组拟合与重采样结果，绘制图 5c 的参照敏感性和合并散点图。"""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from sivak_reference import REFERENCE
from sivak_seeds_plot import plot as plot_points


def plot(folder):
    plot_points(folder, 'pooled')
    with (folder/'fits.csv').open() as stream:
        changes = {(r['batch'], r['source']): float(r['change']) for r in csv.DictReader(stream)
                   if r['method'] == 'caption' and r['window'] == 'selected'
                   and r['source'] in ('reference', 'all')}
    with (folder/'sampling.csv').open() as stream:
        spans = {(r['batch'], r['noise']): (float(r['low']), float(r['high']))
                 for r in csv.DictReader(stream) if r['method'] == 'caption'
                 and r['source'] == 'all' and r['metric'] == 'change'}
    ink, muted, old, new, pooled = '#142f48', '#4b667a', '#617d98', '#ac551e', '#007a6b'
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.6, 5.2), width_ratios=[1.17, 1])
    fig.subplots_adjust(left=.097, right=.959, top=.696, bottom=.245, wspace=.38)
    fig.text(.035, .89, '只换理想参照，学习速度变化的方向就会翻转', fontsize=17, weight=600)
    fig.text(.035, .821, '码距 13 → 15    /    式 (8)    /    固定 16 条训练轨迹的 224 个策略观测点    /    第 220–330 轮',
             color=muted)
    for ax in (a, b):
        ax.grid(axis='x', color='#dce5ed')
        ax.set_axisbelow(True)
        ax.spines['left'].set_visible(False)
        ax.tick_params(axis='y', length=0, pad=8)
        ax.set_ylim(-.56, 2.56)
    a.set_title('速度变化与测量重抽的中央 95% 范围', loc='left', pad=15, weight=600)
    a.axvline(0, lw=1, color=muted)
    paper = changes['pooled', 'reference']
    a.axvline(paper, color=ink, lw=1.4, ls='--', label=f'图 5b 同轮重算 {paper:+.2%}')
    for y, (batch, color) in enumerate([('pooled', pooled), ('repeat', new), ('original', old)]):
        low, high = spans[batch, 'decoder']
        value = changes[batch, 'all']
        a.hlines(y, low, high, color=color, lw=3)
        a.scatter(value, y, s=80, color=color, zorder=3, edgecolor='white')
        a.text(value, y+.15, f'{value:+.2%}', ha='center', va='bottom', color=color, weight=600,
               bbox=dict(facecolor='white', edgecolor='none', pad=.5))
    a.set(yticks=[0, 1, 2], yticklabels=['合并参照', '新参照', '原参照'], xticks=[-.2, -.1, 0, .1, .2])
    a.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    a.legend(frameon=False, loc='upper left', bbox_to_anchor=(0, -.14))
    b.set_title('参照样本翻倍前后的区间宽度（百分点）', loc='left', pad=15, weight=600)
    for batch, color, offset, label in [('original', old, .17, '原参照'), ('pooled', pooled, -.17, '合并参照')]:
        widths = []
        for noise in ('decoder', 'policy', 'ideal'):
            low, high = spans[batch, noise]
            widths.append(100*(high-low))
        bars = b.barh([y+offset for y in range(3)], widths, height=.28, color=color, label=label)
        b.bar_label(bars, fmt='%.2f', padding=4, color=ink, fontsize=9)
    b.set(yticks=[0, 1, 2], yticklabels=['同时重抽', '只抽策略', '只抽理想'])
    b.margins(x=.18)
    b.legend(frameon=False, ncol=2, loc='upper left', bbox_to_anchor=(0, -.14))
    fig.text(.035, .045, '每个码距的策略共用一份理想参照。左图同时重抽理想和策略的失败计数，区间仅描述固定训练后的测量波动。', color=muted)
    fig.savefig(folder/'reference.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=REFERENCE)
    plot(parser.parse_args().output)
