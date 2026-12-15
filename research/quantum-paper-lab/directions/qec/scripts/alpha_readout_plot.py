"""Replot the archived reference, simulation and separate diagnostic."""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def plot(directory):
    with (directory/'comparison.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    colors = ['#2456ad', '#008678', '#8a47bb']
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.3), layout='constrained')
    for ax, kind in zip(axes, ('log10_density', 'posterior')):
        for state, color in enumerate(colors):
            subset = [r for r in rows if r['quantity'] == kind and int(r['state']) == state]
            x = [float(r['z']) for r in subset]
            ax.plot(x, [float(r['simulated']) for r in subset], color=color, lw=2)
            if kind == 'posterior':
                ax.plot(x, [float(r['diagnostic_value']) for r in subset],
                        ls='--', lw=1.6, color=color)
            ax.scatter(x, [float(r['paper']) for r in subset], facecolor='white',
                       edgecolor=color, lw=.75, s=9, zorder=3)
        ax.set_xlabel('Projected IQ signal z')
        ax.grid(color='#dce2eb', lw=.7)
        ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
    axes[0].set(title='Readout density', ylabel='log$_{10}$ density', ylim=(-5.1, .6))
    axes[0].legend([Line2D([], [], color=c, label=f'|{i}⟩') for i, c in enumerate(colors)],
                   ['|0⟩', '|1⟩', '|2⟩'], ncol=3, loc='lower center', framealpha=.97)
    axes[1].set(title='Three-state posterior', ylabel='Probability', ylim=(-.05, 1.05),
                xlim=(.15, 2.15))
    axes[1].legend([Line2D([], [], color='#253857', **kw) for kw in
                    [dict(marker='o', mfc='white', ls='none'), dict(), dict(ls='--')]],
                   ['Paper (digitized)', 'Caption 0.5%', 'Diagnostic 0.1%'],
                   loc='center', framealpha=.97, fontsize=9)
    fig.suptitle('AlphaQubit   /   Extended Data Fig. 2a     •     SNR = 10,  t = 0.01')
    fig.savefig(directory/'comparison.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    plot(Path(sys.argv[1]))
