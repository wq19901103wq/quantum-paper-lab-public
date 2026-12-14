"""Maps and paired changes for the translated XZZX memories."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import get_font_names
from matplotlib.ticker import PercentFormatter

from sivak_scaling import read
from sivak_stim import dependencies

INK, GREY, LIGHT = '#142f48', '#466073', '#dbe5ea'
GREEN, BLUE, RUST = '#087766', '#22569c', '#bb4619'
FONT = next((f for f in ('PingFang SC', 'Noto Sans CJK SC', 'Hiragino Sans GB',
                         'Microsoft YaHei') if f in get_font_names()), 'sans-serif')


def save(fig, path):
    fig.savefig(path, dpi=144, facecolor='white')
    plt.close(fig)


def region(channels, path):
    """Draw each gate once in native d15 geometry, rotated to put the edges upright."""
    circuit, noise, _ = dependencies()
    data, checks, _ = circuit.surface_coordinates(15)
    xy = np.array([v[:2] for v in data+checks]) @ np.array([[1, 1], [-1, 1]])
    pairs = noise.order_qubit_pairs(15)
    levels = np.full(len(xy)+len(pairs)//2, -1)
    levels[channels.d15] = channels.depth
    fig = plt.figure(figsize=(11.4, 6.3))
    ax = fig.add_axes([.026, .057, .457, .815])
    info = fig.add_axes([.52, .067, .47, .80])
    ax.set_aspect('equal')
    ax.axis('off')
    info.axis('off')
    info.set(xlim=(0,1), ylim=(0,1))
    fig.text(.043, .908, '把码距 13 嵌入 15，哪些门看到了相同的局部电路？', size=18, weight=600)
    notes = [
        ('只在码距 15 出现', '这些通道仍参与整码训练。'),
        ('门可以配对，局部结构有差异', '奖励集合或反向探测区不同。'),
        ('直接更新条件一致', '继续检查相邻门时，出现差异。'),
        ('连续两层一致', '奖励依赖的门也满足直接更新条件。'),
        ('连续三层一致', '再向外检查一层，仍然一致。')]
    for i, (color, (label, note)) in enumerate(zip(
            [LIGHT, '#92a6b6', '#159887', BLUE, RUST], notes)):
        level = i-1
        lines = [xy[[a,b]] for (a,b), g in pairs.items() if a < b and levels[g] == level]
        ax.add_collection(LineCollection(lines, colors=color, linewidths=1.2 if i < 2 else 1.9))
        points = xy[levels[:len(xy)] == level]
        ax.scatter(*points.T, s=15 if i < 2 else 25, color=color, zorder=4+i)
        y = .913 - .176*i
        info.scatter(.032, y, s=95, color=color)
        info.text(.088, y, label, va='center', fontsize=13, weight=600)
        info.text(.91, y, f'{int((levels == level).sum())} 个', va='center', ha='right',
                  fontsize=14, weight=600)
        info.text(.088, y-.077, note, va='center', fontsize=10.7, color=GREY)
    info.text(.015, .002, '各组互斥。点表示单比特门通道，线表示 CZ 通道。', fontsize=10, color=GREY)
    ax.margins(.015)
    save(fig, path)


def compare(speeds, measurement, path):
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 6.0))
    fig.subplots_adjust(left=.103, right=.952, top=.739, bottom=.205, wspace=.36)
    fig.text(.042, .903, '码距 13 增至 15，学习速度改变了多少？', size=19, weight=600)
    fig.text(.043, .837, '向左表示减速，向右表示加速。每个编号先平均两套门灵敏度，汇总取四组均值之比减一。',
             color=GREY, size=11)
    def changes(metric):
        a = speeds[speeds.metric == metric]
        return {r.source: r.change_pct for r in a}
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.grid(axis='x', color=LIGHT, lw=.8)
        ax.tick_params(length=0, pad=8)
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=1))
        ax.set(ylim=(-.7, 5.65), yticks=np.arange(5), yticklabels=['四组汇总', '种子 4', '种子 3', '种子 2', '种子 1'])
        ax.axvspan(-.000001, .000001, color=GREY, lw=1.1)
        ax.axhspan(-.47, .47, color='#eff4f7', zorder=-1)
    names = ['all', 'r4', 'r3', 'r2', 'r1']
    ax = axes[0]
    ax.set_title('整码  ·  式 (8) 收敛系数', loc='left', size=13, weight=600, pad=12)
    a = changes('eq8')
    band = measurement[(measurement.metric == 'change') & (measurement.method == 'caption')][0]
    ax.plot([100*band.low, 100*band.high], [0, 0], lw=3.5, color='#96b7d8', solid_capstyle='round')
    ax.scatter([a[n] for n in names], range(5), color=BLUE, s=[84,44,44,44,44], zorder=4)
    ax.axvline(a['paper'], ymax=.865, color=RUST, ls='--', lw=1.4)
    ax.text(a['paper'], 5.04, f"原图约 {a['paper']:+.2f}%", color=RUST, ha='center', size=10.5)
    ax.text(a['all'], -.47, f"{a['all']:+.2f}%", color=BLUE, ha='center', size=11)
    ax.margins(x=.18)
    ax = axes[1]
    ax.set_title('局部  ·  超额错误的衰减速率', loc='left', size=13, weight=600, pad=12)
    for key, label, color, offset, marker in [('gate','门错误率',GREEN,.135,'o'),
                                                 ('detector','探测事件率',RUST,-.135,'D')]:
        a = changes(key)
        ax.scatter([a[n] for n in names], np.arange(5)+offset, color=color, marker=marker,
                   s=[74,40,40,40,40], label=f"{label}  {a['all']:+.2f}%", zorder=4)
    ax.legend(loc='upper center', ncol=2, frameon=False, columnspacing=.8, handletextpad=.3)
    ax.margins(x=.14)
    fig.text(.043, .081, '左图横线为固定训练后仅重抽解码计数的中央 95% 范围。右图只看直接更新条件一致的门及其奖励，纵向错开便于阅读。',
             size=10.4, color=GREY)
    save(fig, path)


def plot(output):
    with plt.rc_context({'font.family': FONT, 'text.color': INK, 'xtick.color': GREY, 'ytick.color': INK}):
        region(read(output, 'channels'), output/'region.png')
        compare(read(output, 'speeds'), read(output, 'measurement'), output/'changes.png')
