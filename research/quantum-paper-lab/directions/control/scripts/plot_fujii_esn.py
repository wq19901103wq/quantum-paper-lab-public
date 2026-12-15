"""Plot paper and simulated Fig. 14 capacities in the same coordinates."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from fujii_esn import CASES, SIZES


def plot(table, output):
    with table.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    colors = ['#963c2a', '#cf5d1a', '#cf970d', '#679936', '#118a7c', '#04679e', '#434598', '#a33883']
    fig, axes = plt.subplots(2, 3, figsize=(13.6, 8.2), sharex=True, sharey=True)
    titles = ('A   Published sum', 'B   Omit PC delay zero', 'C   Shorter sums')
    for i, case in enumerate(CASES):
        for j, (stm, pc, passed) in enumerate([('stm', 'pc', 'both'),
                                               ('stm', 'pc_without_zero', 'both_without_zero'),
                                               ('stm_short', 'pc_short', 'both_short')]):
            ax = axes[i, j]
            group = [r for r in rows if r['case'] == case]
            for n, color in zip(SIZES, colors):
                subset = [r for r in group if int(r['size']) == n]
                def values(key):
                    return [float(r[key]) for r in subset]
                ax.plot(values('paper_stm'), values('paper_pc'), 's', color=color,
                        ms=3.1, markerfacecolor='none', markeredgewidth=.75)
                ax.plot(values(stm), values(pc), '-', color=color, lw=1.25)
            count = sum(r[passed] == 'True' for r in group)
            ax.text(.035, .95, f'{count} / 320', va='top', transform=ax.transAxes, fontsize=11)
            ax.set(xlim=(2,20), ylim=(-1,7.7), xticks=range(2,21,3))
            ax.grid(alpha=.16)
            ax.spines[['top','right']].set_visible(False)
            if i == 0:
                ax.set_title(titles[j], loc='left', pad=13, fontweight='bold')
            else:
                ax.set_xlabel('Short-term memory')
            if j == 0:
                ax.set_ylabel(('I    −1 / +1' if i == 0 else 'II   0 / 1')+'     Parity check')
    fig.suptitle('Echo state networks   /   Fujii & Nakajima, Fig. 14', x=.055, ha='left', fontsize=17)
    handles = [Line2D([], [], color=c, lw=3, label=str(n)) for n,c in zip(SIZES, colors)]
    handles += [Line2D([], [], color='#333333', marker='s', mfc='none', ls='', label='Paper'),
                Line2D([], [], color='#333333', label='Simulation')]
    fig.legend(handles=handles, ncol=10, loc='lower center', bbox_to_anchor=(.5,.033), frameon=False)
    fig.text(.5,.013, 'Counts require both coordinates to pass. B and C are diagnostics. '
             'Lines follow the assumed radius order. Standard deviations are in the table.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .095, 1, .95))
    fig.savefig(output, dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    plot(args.table, args.output)
