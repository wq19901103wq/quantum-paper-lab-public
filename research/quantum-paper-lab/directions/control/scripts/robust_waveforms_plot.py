"""Compare the simulated gates with the independent digitized traces."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np


def plot(folder):
    with (folder/'comparison.csv').open() as f:
        rows = list(csv.DictReader(f))
    ink, blue, orange, teal, grey = '#152c43', '#3469bc', '#c85827', '#108579', '#dee4ec'
    plt.rcParams.update({'text.color': ink, 'axes.labelcolor': ink, 'xtick.color': ink,
                         'ytick.color': ink, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#bdc9d4', 'font.size': 10})
    fig, axes = plt.subplots(3, 2, figsize=(11, 9.6))
    fig.subplots_adjust(left=.08, right=.97, top=.865, bottom=.10, wspace=.23, hspace=.54)
    fig.text(.08, .952, 'Detuning-robust X rotations', fontsize=20, weight='bold')
    fig.text(.08, .919, 'Kuzmanović et al.   /   Appendix A     •     Simulation from the published controls, without retraining',
             fontsize=11)
    for i, (ax, metric, label) in enumerate(zip(axes.flat,
            ['c0_sq', 'cx_sq', 'cy_sq', 'cz_sq', 'log10_error'],
            [r'$c_0^2$', r'$c_x^2$', r'$c_y^2$', r'$c_z^2$', r'$\log_{10}(1-F)$'])):
        panel = [r for r in rows if r['metric'] == metric]
        line = [r for r in panel if r['k'] == '5']
        x = np.array([float(r['delta']) for r in line])
        ax.axvspan(-.4, .4, color='#e5f4ee', zorder=0)
        ax.grid(axis='y', color='#e6ebf2', lw=.65)
        for key, name, color, ls in [('archived_model','Local network',orange, '--'),
                                     ('paper_pulse','Published pulse',blue, '-'),
                                     ('paper','Figure readout',ink, 'o')]:
            ax.plot(x, [float(r[key] or 'nan') for r in line], ls, label=name,
                    color=color, markersize=2.7, markeredgewidth=0, lw=1.7)
        ax.set_xlim(-2, 2)
        ax.set_xticks([-2, -1, -.4, 0, .4, 1, 2])
        ax.set_title(('Fig. 5   ' if i < 4 else 'Fig. 6   ')+label+r'     /     $\theta=\pi/2$',
                     loc='left', fontsize=12)
    ax.set_xlabel(r'Detuning  $\delta/\Omega_{2\pi}$')
    fig.legend(*ax.get_legend_handles_labels(), loc='lower left', bbox_to_anchor=(.07,.008),
               ncol=3, frameon=False)
    ax = axes[2, 1]
    grid = np.array([{'True': 1, 'False': 2, '': 0}[r['paper_pulse_inside']]
                     for r in panel if r['region'] == 'training']).reshape(11, 17)
    ax.imshow(grid, aspect='auto', origin='lower', cmap=ListedColormap([grey, teal, orange]),
              interpolation='nearest', extent=(-.425,.425,-.5,10.5))
    ax.set_title('Fig. 6   All training-region comparisons', loc='left', fontsize=12)
    ax.set(xticks=[-.4,-.2,0,.2,.4], yticks=range(0,11,2), ylabel='Angle index k',
           xlabel=r'Detuning  $\delta/\Omega_{2\pi}$')
    fig.legend(handles=[Patch(color=c, label=f'{name} ({(grid==i).sum()})')
                        for i, c, name in [(1,teal,'Inside'),(2,orange,'Outside'),(0,grey,'Missing')]],
               loc='lower right', bbox_to_anchor=(.97,.008), ncol=3, frameon=False)
    fig.savefig(folder/'comparison.png', dpi=146)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    plot(parser.parse_args().folder)
