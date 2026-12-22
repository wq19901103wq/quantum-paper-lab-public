"""Plot paired Iris error counts and the effect of sampling and scaling."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(folder):
    stats = json.loads((folder/'metrics.json').read_text())
    with (folder/'splits.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['scheme'] == 'random' and r['fit'] == 'all']
    modes = [('linear', 'No mapping', '#16667c'), ('map_first', 'Map before scaling', '#c14e2b')]
    cases = [('random', 'all'), ('random', 'train'), ('balanced', 'all'), ('balanced', 'train')]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.2, 4.4), layout='constrained')
    fig.suptitle('Iris 2 vs 3   /   1,000 paired splits, 20 tests per split', weight='bold')
    for ax in (a, b):
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.grid(axis='y', color='#dee5e9')
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=7)
    last = 0
    for i, (mode, label, color) in enumerate(modes):
        dx = (i-.5)*.4
        counts = np.bincount([len(r['wrong_rows'].split()) for r in rows if r['mode'] == mode])
        last = max(last, len(counts))
        a.bar(np.arange(len(counts))+dx, counts, .37, color=color, label=label)
        errors = [stats['results'][s][f][mode]['wrong'] for s, f in cases]
        rates = np.array(errors)*100/(stats['repeats']*stats['test_size'])
        bars = b.bar(np.arange(4)+dx, rates, .37, color=color)
        b.bar_label(bars, fmt='%.3f', padding=4, fontsize=9, color=color)
    a.set(xticks=np.arange(last), xlabel='Errors in a single test set', ylabel='Number of splits',
          title='Uniform split, scaling fitted to all 100 samples')
    a.legend(frameon=False)
    b.set(ylim=(0, 10.6), ylabel='Mean test error (%)', title='Effect of split and scaling choices')
    b.set_xticks(range(4), ['Uniform\nall', 'Uniform\ntrain only', 'Balanced\nall', 'Balanced\ntrain only'])
    b.set_xlabel('Split rule and samples used to fit scaling')
    fig.savefig(folder/'comparison.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    plot(parser.parse_args().folder)
