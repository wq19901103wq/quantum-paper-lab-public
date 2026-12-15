"""Plot original point estimates against the three paired decoders."""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt


def plot(folder):
    with (folder/'comparison.csv').open(newline='') as stream:
        data = list(csv.DictReader(stream))
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.1), sharex=True, layout='constrained',
                             gridspec_kw={'height_ratios': (2, 1)})
    for col, d in enumerate((3, 5, 7)):
        upper, lower = axes[:, col]
        rows = [r for r in data if int(r['distance']) == d]
        n = [int(r['rounds']) for r in rows]
        upper.set_title(f'd = {d} vs {d+2}', loc='left', weight='bold')
        for mode, label, color, style in [('standard', 'MWPM', '#236dae', '-'),
                                          ('correlated', 'Two-pass', '#b84219', '--'),
                                          ('undecomposed', 'Undecomposed', '#13765f', ':')]:
            upper.plot(n, [float(r[mode]) for r in rows], style, label=label, color=color)
            lower.plot(n, [float(r[mode+'_delta']) for r in rows], style, color=color)
        upper.errorbar(n, [float(r['paper']) for r in rows], yerr=[float(r['bar_half']) for r in rows],
                       fmt='o', ms=3.6, color='#202632', label='ED8a', linewidth=1.2)
        lower.axhline(0, color='#202632', linewidth=.8)
        lower.set_xticks([1, 4, 8, 12, 16, 20])
        lower.set_xlabel('QEC rounds')
        for ax in (lower, upper):
            ax.spines[['right', 'top']].set_visible(False)
            ax.grid(axis='y', alpha=.22)
    axes[0, 0].set_ylabel('LEPR ratio')
    axes[1, 0].set_ylabel('Model minus ED8a')
    axes[0, 0].legend(frameon=False, fontsize=9, ncol=2)
    fig.savefig(folder/'comparison.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    plot(Path(sys.argv[1]))
