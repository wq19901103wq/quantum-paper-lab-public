"""比较图 5b 起点和理想控制。两幅图共用同组的噪声参数。"""
import argparse
from pathlib import Path

import matplotlib
import numpy as np
matplotlib.use('Agg')
from matplotlib import font_manager, pyplot as plt, ticker

from sivak_scaling import read


def style():
    for font in ('PingFang SC', 'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei'):
        if font in font_manager.get_font_names():
            plt.rcParams['font.family'] = ['DejaVu Sans', font]
            break
    ink = '#192e44'
    plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#98abb9', 'axes.labelcolor': ink,
                         'text.color': ink, 'xtick.color': ink, 'ytick.color': ink})
    return ink


def plot(folder):
    ink = style()
    prior, rates = read(folder, 'prior'), read(folder, 'joint')
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.25))
    fig.subplots_adjust(left=.088, right=.978, bottom=.28, top=.85, wspace=.26)
    for ax, epoch, title in zip(axes, (0, -1), ('训练前', '理想控制（保留底噪）')):
        p = prior[prior.epoch == epoch]
        ax.set_title(title, loc='left', fontsize=14, pad=12)
        ax.grid(axis='y', color='#e1e8ed')
        ax.set_axisbelow(True)
        ax.set_xlabel('码距 d')
        ax.set_xticks(p.d)
        ax.fill_between(p.d, 80*p.paper_L, 120*p.paper_L, color='#e1e6ec')
        ax.plot(p.d, 100*p.paper_L, 'o-', color=ink, label='论文读数及 ±20% 范围', lw=2.4)
        ax.plot(p.d, 100*p.old_L, 'o-', color='#7a8496', label='原参照（无标签）', ms=7, mfc='white')
        ax.plot(p.d, 100*p.ler, '+--', color='#334dd0', label='仅补解码先验', ms=6)
        for mode, label, style, color in [
            ('arity', '按单、双比特门标定', 's-', '#008674'),
            ('gate', '按门名标定（横轴超差）', '^--', '#a3630f'),
            ('channel', '按控制通道标定', 'D-', '#bb4355'),
        ]:
            t = rates[(rates.epoch == epoch) & (rates.mode == mode)]
            ax.errorbar(t.d, 100*t.ler, yerr=[100*(t.ler-t.lo), 100*(t.hi-t.ler)],
                        fmt=style, color=color, ms=4.5, capsize=2.5, label=label)
    axes[0].set_ylabel('每周期逻辑错误率（%）')
    axes[0].set_ylim(0, 23)
    axes[1].set_ylabel('每周期逻辑错误率（%，对数刻度）')
    axes[1].set_yscale('log')
    axes[1].set_yticks([.002, .005, .01, .02, .05, .1, .2])
    axes[1].yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:g}'))
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncols=3,
               frameon=False, bbox_to_anchor=(.5, .035))
    fig.savefig(folder/'paired.png', dpi=160)
    plt.close(fig)


def plot_readout(folder):
    """同一批样本换算成每周期错误率后，与原图对应点的相对差。"""
    ink = style()
    data = read(folder, 'readout')
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8), width_ratios=[7, 3], sharey=True)
    fig.subplots_adjust(left=.096, right=.978, bottom=.27, top=.79, wspace=.07)
    fig.text(.096, .91, '图 5b    换算方式对训练前的影响更大', fontsize=16)
    for ax, epoch, name in zip(axes, (0, -1), ('训练前', '理想控制')):
        ax.set_title(name, loc='left', fontsize=12, pad=8)
        ax.axhspan(-20, 20, color='#e2f1ed', label='预定容差 ±20%')
        ax.axhline(0, lw=1, color=ink)
        ax.grid(axis='y', color='#d8e1e7', linewidth=.6)
        ax.set_axisbelow(True)
        for shift, method, label, marker, color in [
                (-.38, 'parity', '奇偶', 'o', '#265caa'),
                (0., 'any', '至少一次', 's', '#00816d'),
                (.38, 'linear', '线性', '^', '#bd551c')]:
            t = data[(data.mode == 'arity') & (data.epoch == epoch) & (data.method == method)]
            y = 100*t.relative_L
            ax.errorbar(t.d+shift, y, yerr=[100*(t.ler-t.lo)/t.paper_L, 100*(t.hi-t.ler)/t.paper_L],
                        fmt=marker, ms=5, color=color, label=label, capsize=2.5, lw=1.3)
        ax.set(xticks=t.d, xlim=(min(t.d)-1, max(t.d)+1), ylim=(-60, 45), xlabel='码距 d')
    axes[0].set_ylabel('每周期逻辑错误率相对原图的偏差')
    axes[0].yaxis.set_major_formatter(ticker.PercentFormatter(decimals=0))
    fig.legend(*axes[0].get_legend_handles_labels(), frameon=False, ncols=4,
               loc='lower center', bbox_to_anchor=(.5, .07))
    fig.text(.5, .035, '按单比特门和 CZ 分组，底噪比 2∶1（CZ 较高）。误差棒只反映本地采样的 95% 区间。',
             ha='center', color='#43586a', fontsize=9)
    fig.savefig(folder/'readout.png', dpi=160)
    plt.close(fig)


def plot_instances(folder):
    ink = style()
    base = read(folder, 'instances_ideal')
    confirmed = read(folder, 'ideal_confirm')
    starts, extra = (read(folder, name+'_start') for name in ('instances', 'probe'))
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 5.25))
    fig.subplots_adjust(left=.075, right=.975, top=.78, bottom=.29, wspace=.24)
    fig.text(.075, .91, '图 5b    同一套底噪能同时解释理想控制和训练前的错误率吗？', fontsize=16)
    left.set_title('理想控制    奇偶换算', loc='left', pad=10)
    right.set_title('训练前    码距 7，取三种换算中的最低值', loc='left', pad=10)
    for ax in (left, right):
        ax.grid(axis='y', color='#dce5ed', lw=.7)
        ax.set_axisbelow(True)
        ax.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:g}'))
    left.axhspan(.8, 1.2, color='#d9eee7')
    left.axhline(1, lw=1, color=ink)
    left.set(xticks=[3, 5, 7], xlim=(2.2, 7.8), xlabel='码距 d', ylabel='本地错误率 / 原图读数')
    left.set_yscale('log')
    left.set_yticks([.8, 1, 1.2, 1.5, 2, 3, 4, 5])
    left.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:g}'))
    left.yaxis.set_minor_formatter(ticker.NullFormatter())
    left.set_ylim(.67, 5.6)
    ref = 100*starts.paper_L[0]
    right.axhspan(.8*ref, 1.2*ref, color='#d9eee7')
    right.axhline(ref, lw=1, color=ink)
    right.set(xticks=[0, 1], xticklabels=['七个码距共用倍率', '仅约束码距 7，取下端'],
              xlim=(-.5, 1.5), ylim=(2.5, 5), ylabel='每周期逻辑错误率（%）')
    right.text(.5, ref+.08, f'原图 {ref:.3f}%', ha='center', fontsize=10)
    for name, label, offset, marker, color in [
            ('saved', 'CZ 底噪为单比特门的 2 倍', -.22, 'o', '#255b9f'),
            ('boundary', '单比特门底噪接近零', 0., 's', '#946508'),
            ('probe', 'CZ 底噪接近零（事后选点）', .22, 'D', '#b53e55')]:
        t = confirmed if name == 'probe' else base[base.source == name]
        left.errorbar(t.d+offset, t.parity/t.paper_L,
                      yerr=[(t.parity-t.lo)/t.paper_L, (t.hi-t.parity)/t.paper_L],
                      fmt=marker, color=color, capsize=4, label=label, ms=5)
        t = extra if name == 'probe' else starts[starts.source == name]
        for x, choice in enumerate(('common', 'edge')):
            low, med, high = np.quantile(100*t.linear[t.choice == choice], [.05, .5, .95])
            right.errorbar(x+offset, med, yerr=[[med-low], [high-med]], fmt=marker, ms=5,
                           color=color, capsize=4, lw=1.6)
    left.annotate(f'{confirmed.rel_parity[-1]:+.2%}', (7.22, 1+confirmed.rel_parity[-1]),
                  xytext=(-5, 11), textcoords='offset points', ha='right', color='#b53e55')
    fig.legend(*left.get_legend_handles_labels(), frameon=False, ncols=3, loc='lower center',
               bbox_to_anchor=(.5, .098))
    fig.text(.5, .052, '绿色为原图读数 ±20%。左图为 95% 区间（蓝、黄逐点，红色独立复测三点同时覆盖）。右图为中位数与第 5 至 95 百分位。',
             ha='center', color='#43586a', fontsize=9)
    fig.savefig(folder/'instances.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--readout', action='store_true')
    parser.add_argument('--instances', action='store_true')
    args = parser.parse_args()
    if args.instances:
        plot_instances(args.folder)
    elif args.readout:
        plot_readout(args.folder)
    else:
        plot(args.folder)
