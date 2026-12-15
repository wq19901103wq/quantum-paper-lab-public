"""Plot only digitized Fig. 16 lower-panel strokes, with all local simulations."""
import argparse
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(data, output):
    with open(data, newline="") as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(3, 1, figsize=(9, 7.6), sharex=True, sharey=True)
    fig.subplots_adjust(left=.105, right=.963, top=.87, bottom=.105, hspace=.31)
    for i, ax in enumerate(axes):
        group = [r for r in rows if r["scheme"] == str(i+3)]
        visible = [r for r in group if r["center"]]
        count = sum(r["within"] == "True" for r in visible)
        x = [int(r["MHz"]) for r in visible]
        y = [float(r["center"]) for r in visible]
        err = [(float(r["high"])-float(r["low"]))/2 for r in visible]
        ax.errorbar(x, y, err, fmt="o", ms=3.5, capsize=1.4, color="#006882",
                    label="Paper · stroke midpoint and extent", zorder=4, lw=1)
        ax.plot([int(r["MHz"]) for r in group], [float(r["local"]) for r in group],
                ".-", color="#c34c23", ms=4, lw=1.5, label="Simulation · 1 MHz grid")
        ax.set(xlim=(-23, 50), ylim=(.943, 1.004), yticks=[.95, .96, .97, .98, .99, 1])
        ax.set_title(f"{i+3} segments", loc="left", weight="bold", size=11)
        ax.set_title(f"{count} of {len(visible)} within stroke", loc="right", size=10)
        ax.grid(alpha=.22)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].set_ylabel("Maximum transition probability", labelpad=12)
    axes[-1].set_xlabel("Detuning (MHz)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(.53,.96))
    fig.suptitle("Ramsey transfer  /  Fig. 16, lower panel", weight="bold")
    fig.text(.53,.021,"Zoomed to the paper's probability range. Gaps in teal indicate no complete stroke at that frequency.",
             ha="center", fontsize=9, color="#374858")
    fig.savefig(output, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("output")
    args = p.parse_args()
    plot(args.csv, args.output)
