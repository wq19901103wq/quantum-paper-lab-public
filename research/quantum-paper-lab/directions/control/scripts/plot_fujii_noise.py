"""Fig. 10 clouds including all unpaired and negative observations."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def plot(source, destination):
    with source.open() as stream:
        rows = list(csv.DictReader(stream))
    fig, axes = plt.subplots(2, 5, figsize=(14, 6.6), sharex=True, sharey=True)
    for i, model in enumerate(("variance", "std_pc_without_d0")):
        for j, sigma in enumerate((0, 1e-6, 1e-5, 1e-4, 1e-3)):
            ax = axes[i, j]
            group = [r for r in rows if r["model"] == model and float(r["sigma"]) == sigma]
            for key, color, marker in (("paper", "#1564a4", "o"), ("simulation", "#b2461f", "+")):
                points = [r for r in group if r[key+"_point"]]
                ax.plot([float(r[key+"_stm"]) for r in points], [float(r[key+"_pc"]) for r in points],
                        marker, color=color, ms=6, mfc="none", mew=1.15, label=key.capitalize())
            for r in group:
                if r["status"] == "matched":
                    ax.plot([float(r[k+"_stm"]) for k in ("paper", "simulation")],
                            [float(r[k+"_pc"]) for k in ("paper", "simulation")],
                            color="#8899aa", alpha=.7, lw=.8, zorder=0)
            count = sum(r["status"] == "matched" for r in group)
            total = sum(bool(r["paper_point"]) for r in group)
            ax.text(.95, .92, f"{count}/{total}", transform=ax.transAxes, ha="right", fontsize=11)
            if not i:
                ax.set_title("Ideal" if not j else rf"$\sigma=10^{{{j-7}}}$", pad=10)
            if not j:
                ax.set_ylabel(("Variance, PC from d = 0" if not i else "SD, PC from d = 1")+"\nParity capacity")
            ax.grid(color="#dce3ea", lw=.6)
            ax.spines[["top", "right"]].set_visible(False)
    fig.subplots_adjust(top=.83, left=.069, right=.985, bottom=.115, hspace=.12, wspace=.11)
    fig.text(.07, .945, "Readout noise in a five-spin reservoir", fontsize=17, weight="bold")
    fig.legend(axes[0, 0].lines[:3], ["Figure 10", "Simulation", "One possible matching"], ncol=3,
               frameon=False, loc="upper right", bbox_to_anchor=(.985, .988))
    fig.supxlabel("Short-term memory capacity", y=.025)
    fig.savefig(destination, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    plot(args.source, args.destination)
