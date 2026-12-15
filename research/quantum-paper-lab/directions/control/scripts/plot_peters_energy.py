"""Paired differences for the three definitions in the author's Fig. 4 analysis."""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
with (root / 'comparison.csv').open(newline='') as stream:
    pairs = {(r['metric'], r['left'], r['right']): r for r in csv.DictReader(stream)
             if r['scenario'] == 'hot_delta12p5' and r['right']}
fig, axes = plt.subplots(1, 3, figsize=(10, 4.45), sharex=True, sharey=True)
fig.subplots_adjust(left=.178, right=.97, bottom=.235, top=.71, wspace=.115)
for ax, (metric, title) in zip(axes, [('546us', '546 µs  ·  final survivors'),
                                     ('trapped_546us', '546 µs  ·  still trapped'),
                                     ('full_trajectory', 'Full trace  ·  final survivors')]):
    ax.axvline(0, color='#68727a', lw=1.05)
    ax.grid(axis='x', color='#e6e9ea', lw=.75)
    ax.set_axisbelow(True)
    for y, name in enumerate(['mlp', 'affine', 'mlp_4x']):
        sign = 1 if name == 'mlp' else -1
        row = pairs[(metric, name, 'mlp_large') if sign == 1 else (metric, 'mlp_large', name)]
        for field, marker, dy, col in [('author', 'o', .12, '#165d80'),
                                       ('retrained', 'D', -.12, '#ce5b22')]:
            value = sign*float(row[field+'_uK'])
            half = (float(row[field+'_hi'])-float(row[field+'_lo']))/2
            ax.errorbar(value, y+dy, xerr=half, fmt=marker, color=col, capsize=3, ms=5,
                        lw=1.55, label=field if not y else None)
    ax.set_title(title, fontsize=10, pad=10, color='#263a4a')
    ax.set_xlim(-45, 102)
    ax.set_xticks([-40, 0, 40, 80])
    ax.set_ylim(2.48, -.48)
    ax.set_yticks([0, 1, 2], ['Small MLP', 'Affine', 'Small MLP (4×)'])
    ax.tick_params(length=0, pad=6, labelsize=9)
    for spine in ax.spines.values():
        spine.set_visible(False)
fig.text(.035, .9, 'Energy advantage of the large MLP', size=16, weight='bold', color='#192f41')
fig.text(.035, .828, '800 µK, +12.5 MHz     /     5 training seeds     /     1,000 shared test episodes per policy',
         color='#415461', size=10)
fig.text(.56, .116, 'Other controller minus large MLP (µK)    ·    paired 95% intervals', ha='center', size=10)
fig.legend(axes[0].get_legend_handles_labels()[0],
           ['Published policies', 'Retrained policies (4× comparator kept fixed)'],
           loc='lower center', frameon=False, ncol=2, fontsize=9)
fig.savefig(root / 'comparison.png', dpi=140)
