"""Compare the Fig. 5c coefficient, endpoint uncertainty and local gate diagnostic."""
import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter

from sivak_scaling import read
from sivak_size import SIZE


def plot(folder=SIZE):
    slopes = read(folder, 'slopes')
    fits = slopes[(slopes.method == 'caption') & (slopes.d != 'all')]
    bounds = read(folder, 'sampling')
    trends = read(folder, 'trends')
    local = read(folder/'local', 'speeds')
    t = json.loads((folder/'metrics.json').read_text())['common_epochs']
    for font in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB', 'Microsoft YaHei'):
        if font in font_manager.get_font_names():
            plt.rcParams['font.family'] = [font, 'DejaVu Sans']
            break
    ink, blue, orange, teal = '#1e3346', '#2167b0', '#be571c', '#007d73'
    plt.rcParams.update({'font.size': 10, 'text.color': ink, 'axes.labelcolor': ink,
                         'xtick.color': ink, 'ytick.color': ink, 'axes.edgecolor': '#b5c4d2',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.6, 4.6), width_ratios=[1.15, .82, 1])
    fig.subplots_adjust(left=.056, right=.98, bottom=.27, top=.76, wspace=.39)
    fig.text(.025, .907, '图 5c    码距增大时，每轮能消除多少剩余误差？', fontsize=17, weight=600)
    fig.text(.026, .842, f'每门 30 个控制量    /    两组门灵敏度 A、B，各配相同的两个训练种子'
             f'    /    逻辑指标取第 {t[0]}–{t[-1]} 轮中共同合格的 {len(t)} 个时刻')
    for axis, title in zip((a, b, c), ('逻辑收敛系数  100γ', '码距 3 到 15 的相对变化', '可调门错误的下降速度')):
        axis.set_title(title, loc='left', fontsize=12, pad=10, weight=600)
        axis.grid(axis='x' if axis is b else 'y', color='#e1e8ef')
        axis.set_axisbelow(True)
    d = fits.d.astype(int)
    joint = bounds[(bounds.noise == 'both') & (bounds.method == 'caption') & (bounds.source == 'AB')]
    band = joint[np.isin(joint.metric, [f'd{i}' for i in d])]
    if band.metric.tolist() != [f'd{i}' for i in d]:
        raise ValueError('Missing or unordered intervals')
    a.fill_between(d, band.low, band.high, color=teal, alpha=.13, lw=0)
    for column, label, style, color in [('paper', '原图重算', 's--', ink), ('A', 'A', '.:', blue),
                                        ('B', 'B', '.:', orange), ('mean', '两组均值', 'o-', teal)]:
        a.plot(d, fits[column], style, color=color, label=label, lw=1.8, ms=5)
    a.set(xticks=d, xlabel='码距', ylabel='每轮消除的差距（%）')
    a.legend(loc='upper left', bbox_to_anchor=(-.04, -.22), ncol=4, frameon=False,
             columnspacing=.9, handlelength=1.6, handletextpad=.4)
    b.axvline(0, color=ink, lw=.9)
    for y, (method, source, color) in enumerate([('log_gap', 'AB', teal), ('caption', 'AB', teal),
                                               ('caption', 'B', orange), ('caption', 'A', blue),
                                               ('caption', 'paper', ink)]):
        value = trends[(trends.method == method) & (trends.source == source)].endpoint.item()
        if source != 'paper':
            row = bounds[(bounds.method == method) & (bounds.source == source)
                         & (bounds.metric == 'endpoint') & (bounds.noise == 'both')][0]
            b.hlines(y, row.low, row.high, color=color, lw=3, alpha=.62)
        b.scatter(value, y, color=color, marker='s' if source == 'paper' else 'o', s=36)
    b.set(yticks=range(5), yticklabels=['式 (9) 均值', '式 (8) 均值', 'B', 'A', '原图重算'],
          ylim=(-.6, 4.6), xlabel='负值表示大码距学得慢')
    b.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for mode, label, color, style in [('all', '各码距原占比', ink, 's--'),
                                      ('standardized', '统一局部结构占比', teal, 'o-')]:
        rows = local[(local.min_d == 7) & (local.mode == mode)]
        c.plot(rows.d, rows['mean']/rows['mean'][0]-1, style, label=label, color=color, lw=1.8, ms=5)
    c.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    c.set(xticks=rows.d, xlabel='码距', ylabel='相对码距 7 的变化')
    c.legend(loc='upper left', bbox_to_anchor=(-.05, -.22), ncol=2, frameon=False,
             columnspacing=1, handlelength=1.6, handletextpad=.4)
    fig.text(.026, .032, '左图阴影和中图横线仅表示解码抽样的 95% 区间。中图末行改用指数拟合。'
             '右图只看物理门误差，码距 7 至 15 的共同局部结构覆盖全部门。', color='#4e6273')
    fig.savefig(folder/'size.png', dpi=175)
    plt.close(fig)


if __name__ == '__main__':
    plot()
