"""Plot Fig. 5 single vs ensemble differences on both sets of trajectories."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ensemble_holdout import DELTA, NAMES


def plot(folder):
    with (folder/'comparison.csv').open() as f:
        table = list(csv.DictReader(f))
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.9), sharex=True, sharey='row')
    fig.subplots_adjust(left=.085, right=.985, top=.77, bottom=.14, hspace=.24, wspace=.12)
    fig.text(.085, .925, 'Does the ensemble improve on a single network?', size=17, weight='bold')
    fig.text(.085, .864, 'Ensemble minus single network. Values below zero favor the ensemble.',
             size=10.5, color='#304050')
    labels = ['Released weights', 'Retrain 260121', 'Retrain 260122', 'Retrain 260123']
    for j, name in enumerate(NAMES):
        for i, metric in enumerate(('rmse', 'variance')):
            ax = axes[i, j]
            rows = [r for r in table if r['model'] == name and r['metric'] == metric]
            np.testing.assert_allclose([float(r['detuning']) for r in rows], DELTA)
            old = [float(r['original_ensemble'])-float(r['original_single']) for r in rows]
            new = np.array([float(r['new_gap']) for r in rows])
            ax.axhline(0, c='#47596a', lw=1)
            ax.plot(DELTA, new, c='#00736e', lw=2, label='Fresh test')
            ax.scatter(DELTA, old, s=14, facecolors='none', edgecolors='#bb5114', zorder=3,
                       linewidths=.85, label='Original test')
            ax.text(.96, .94, f'{(new < 0).sum()}/40 lower', ha='right', va='top',
                    transform=ax.transAxes, fontsize=9, color='#135650')
            ax.set_xticks([0, .7, 1.4, 2.1])
            ax.spines[['top', 'right']].set_visible(False)
            ax.spines[['left', 'bottom']].set_color('#afbcc6')
            ax.tick_params(labelsize=9, length=2)
            if i == 0:
                ax.set_title(labels[j], size=11, weight='bold', pad=9)
        axes[0, j].set_ylim(-.05, .16)
        axes[1, j].set_ylim(-.015, .019)
    axes[0, 0].set_ylabel('RMSE difference', labelpad=10)
    axes[1, 0].set_ylabel('Variance difference', labelpad=10)
    axes[0, 0].legend(loc='upper right', bbox_transform=fig.transFigure, bbox_to_anchor=(.99,.955),
                      ncol=2, frameon=False)
    fig.supxlabel(r'Detuning $\Delta/\gamma$', y=.036, size=11)
    fig.savefig(folder/'comparison.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    plot(parser.parse_args().folder)
