"""Plot the paired QV50 compilation times and the contribution of value learning."""
import csv
from pathlib import Path
import sys
from matplotlib import pyplot as plt


def plot(folder):
    with (folder / 'comparison.csv').open() as src:
        rows = list(csv.DictReader(src))
    teal, rust, navy = '#007a77', '#b04b28', '#243855'
    plt.rcParams.update({'font.family': ['Arial Unicode MS', 'PingFang HK', 'DejaVu Sans'],
                         'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#aab5c1', 'text.color': navy, 'axes.labelcolor': navy})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.45), layout='constrained')
    for ax in (a, b):
        ax.grid(axis='y', color='#e6ebf2')
        ax.set_axisbelow(True)
        ax.tick_params(colors=navy, length=0, pad=6)
    a.set_title('每道电路的编译耗时', loc='left', pad=14)
    a.plot([15, 85], [15, 85], '--', color=navy, lw=1.3)
    a.text(24, 31, '逐题时限', color=navy, rotation=14)
    for k, color, label in [('x', rust, '作者 RLIonS 整次搜索'), ('td', teal, '本地学习组')]:
        a.scatter([float(r['cap_s']) for r in rows], [float(r[k+'_elapsed_s']) for r in rows],
                  s=19, alpha=.75, c=color, edgecolors='none', label=label)
    a.set(xlim=(15, 85), ylim=(0, 310), xlabel='原文启发式编译耗时（秒）', ylabel='编译耗时（秒）')
    a.legend(loc='upper left', ncol=2, frameon=False, fontsize=10)
    delta = sorted(int(r['fixed_steps']) - int(r['td_steps']) for r in rows)
    b.set_title('同样搜索五轮，学习多省了多少步', loc='left', pad=14)
    b.bar(range(1, len(rows)+1), delta, width=.9, color=[teal if v > 0 else rust for v in delta])
    b.axhline(0, color=navy, linewidth=.8)
    b.set(xlabel='按节省步数从少到多排序的电路', ylabel='固定组步数减去学习组步数',
          xlim=(0, 101), ylim=(-108, 650), xticks=[1, 20, 40, 60, 80, 100])
    b.text(.04, .90, f'{sum(x>0 for x in delta)} 题更短，{delta.count(0)} 题持平，'
                       f'{sum(x<0 for x in delta)} 题更长', transform=b.transAxes)
    fig.savefig(folder / 'comparison.png', dpi=150)


if __name__ == '__main__':
    plot(Path(sys.argv[1]))
