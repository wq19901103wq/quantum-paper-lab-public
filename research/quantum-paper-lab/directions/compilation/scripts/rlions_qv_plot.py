"""Optional graphic for the published QV means and the simulated sequences."""
import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def plot(folder):
    with (folder / 'comparison.csv').open() as file:
        rows = list(csv.DictReader(file))
    styles = {'x': ('X', '#00635c'), 'heuristic': ('Heuristic', '#66758a'),
              'q': ('Q', '#b04f22'), 'q3': ('Q, SPAM 3', '#4758ae'),
              'linear': ('Linear', '#b04f22')}
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), layout='constrained')
    for ax, number, title in zip(axes, '456', ['Shuttling time', 'Chip layout', 'Numeric encoding']):
        ax.set_title(f'Fig. {number}    {title}', loc='left', weight='bold', fontsize=12, pad=12)
        ax.spines[['right', 'top']].set_visible(False)
        ax.set(xlim=(4, 52), xticks=[6, 14, 22, 30, 38, 46, 50], xlabel='Qubits',
               ylabel='Relative to heuristic (%)' if number == '4' else 'Time steps per two-qubit gate')
        ax.grid(axis='y', color='#dae1e8')
        ax.set_axisbelow(True)
        for key, (label, color) in styles.items():
            points = [r for r in rows if r['figure'] == number and r['method'] == key]
            if points:
                xs = [int(p['ions']) for p in points]
                factor = 100 if number == '4' else 1
                ax.plot(xs, [float(p['simulated']) * factor for p in points], color=color, lw=1.9,
                        label=label if key != 'x' or number != '6' else 'Sinusoidal')
                ax.plot(xs, [float(p['pdf']) * factor for p in points], 'o', ms=4.5, mec=color, mfc='white')
        ax.legend(frameon=False, fontsize=9, loc='upper left' if number != '4' else 'center right')
    fig.legend(handles=[Line2D([], [], color='#193347', marker='o', mfc='white', ls='', label='Paper'),
                        Line2D([], [], color='#193347', label='Replay with archived heuristic baseline')],
               loc='outside lower center', ncols=2, frameon=False)
    fig.savefig(folder / 'curves.png', dpi=140)


if __name__ == '__main__':
    plot(Path(sys.argv[1]))
