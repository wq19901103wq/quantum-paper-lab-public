"""Plot the observed start rates and the conditional d=3 upper bounds in Fig. 5b."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager, pyplot as plt
import numpy as np

from sivak_scaling import read


def plot(folder):
    for family in ('PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei'):
        if family in font_manager.get_font_names():
            plt.rcParams['font.family'] = ['DejaVu Sans', family]
            break
    ink, paper = '#18334a', '#b03536'
    plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#98abb9', 'axes.labelcolor': ink,
                         'text.color': ink, 'xtick.color': ink, 'ytick.color': ink})
    fig, (start, limit) = plt.subplots(1, 2, figsize=(11.6, 4.6), layout='constrained')
    for ax in (start, limit):
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#e1e8ed')
        ax.set_ylim(bottom=0)

    data, si = read(folder, 'joint'), read(folder, 'si1000_joint')
    si = si[si.epoch == 0]
    start.plot(si.d, 100*si.paper_L, 'o-', color=paper, label='论文图 5b 读数', lw=2.3)
    for ratio, marker, color in [(1, 'o', '#295baa'), (2, 's', '#11938c'),
                                 (10, '^', '#cd7d13'), (None, 'D', '#705297')]:
        points = si if ratio is None else data[(data.epoch == 0) & (data.ratio == ratio)]
        err = np.array([points.ler-points.lo, points.hi-points.ler])
        start.errorbar(points.d, 100*points.ler, yerr=100*err, color=color, marker=marker,
                       label=f'门后 1∶{ratio}' if ratio else '物理 SI1000', ms=4, lw=1.6)
    start.set(title='训练前  |  七个码距的变化方向相反', xticks=si.d, ylim=(0, 4.45),
              xlabel='码距 d', ylabel='每周期逻辑错误率 (%)')
    start.legend(framealpha=1, edgecolor='none', ncol=2, loc='center right', fontsize=9)

    bounds = json.loads((folder/'axes.json').read_text())
    ref = 100*bounds[0]['paper_L']
    limit.axhspan(.8*ref, 1.2*ref, color='#fbe7e5')
    limit.axhline(ref, color=paper, lw=1.7)
    limit.text(1.5, 1.035*ref, f'原图约 {ref:.4f}%    阴影为 ±20% 容差', ha='center', color=paper)
    for i, (color, label) in enumerate([('#295baa', '按原图第 500 轮横坐标'),
                                         ('#11938c', '横坐标上限放宽 5%')]):
        heights = [100*b['L_upper'] for b in bounds[i::2]]
        bars = limit.bar(np.arange(4)+.19*(2*i-1), heights, .36, color=color, label=label)
        limit.bar_label(bars, fmt='%.3f', fontsize=8, padding=3)
    limit.set_xticks(np.arange(4), ['默认', '先展开', '分解', '先展开并分解'])
    limit.set(title='理想控制  |  d=3 的两类门后底噪模型', ylim=(0, .26),
              xlabel='Stim 建立错误模型时的处理', ylabel='每周期逻辑错误率的联合 99% 上界 (%)')
    limit.legend(frameon=False, ncol=2, loc='lower center', bbox_to_anchor=(.5, 1.02),
                 fontsize=9, borderaxespad=1.8)
    fig.savefig(folder/'joint.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    plot(parser.parse_args().folder)
