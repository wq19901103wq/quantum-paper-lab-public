"""Winklmann et al., Figs. 6–10. Each trace covers twelve exposure settings."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAMES = [('roi','ROI · radius 5'), ('wiener10','Wiener · 10'), ('rl2','RL · 2'),
         ('rl3','RL · 3'), ('rl4','RL · 4'), ('sr_phase','SR · phase'),
         ('sr_npr','SR · no phase'), ('gn_paper','GN · paper weights'),
         ('gn_camera','GN · camera weights')]


def draw(data, output):
    fig, panels = plt.subplots(3, 3, figsize=(10, 8.2), sharex=True)
    fig.subplots_adjust(left=.09, right=.98, bottom=.1, top=.87, wspace=.24, hspace=.34)
    fig.suptitle("Variance of reconstructed site amplitudes", weight="bold", y=.982, size=15)
    for ax, (variant, title) in zip(panels.flat, NAMES):
        for kind, color in [('occupied','#125b88'), ('empty','#bb4c22')]:
            pts = [x for x in data if x['variant']==variant and x['kind']==kind]
            x = [float(r['exposure_ms']) for r in pts]
            ax.plot(x, [float(r['paper_var']) for r in pts], color=color, lw=1.4,
                    label=f'{kind.capitalize()} · paper')
            ax.plot(x, [float(r['main_var']) for r in pts], color=color, marker='o',
                    markersize=4, markerfacecolor='white', linestyle='none',
                    label=f'{kind.capitalize()} · simulation')
        ax.set_title(title, loc='left', weight='bold', size=10.5)
        ax.set(xticks=[5,20,40,60,80], ylim=(0,None))
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='y', color='#8793a7', alpha=.2)
    fig.legend(*panels[0,0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.53,.95), ncol=4, fontsize=9, frameon=False)
    fig.text(.53,.03,"Exposure (ms)",ha='center',size=12)
    fig.text(.017,.49,"Variance (photoelectrons²)",rotation=90,va='center',size=12)
    fig.savefig(output, dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with args.csv.open(newline='') as f:
        draw(list(csv.DictReader(f)), args.output)
