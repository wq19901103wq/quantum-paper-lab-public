"""Plot all published d=7 markers, showing only the two locally sampled rates."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from graphqec_d7_s1 import replay
from graphqec_d7_endpoint import BASE, estimate


def plot(folder):
    with (folder/"reference.csv").open() as f:
        refs = list(csv.DictReader(f))
    _, local = replay(folder)
    with BASE.open() as f:
        base = {float(r["p"]): r for r in csv.DictReader(f)
                if r["method"] == "ConcatMatching" and r["d"] == "7"}
    navy, teal, brown = "#1c3855", "#007d7b", "#be5423"
    plt.rcParams.update({"font.size": 10, "text.color": navy, "axes.labelcolor": navy,
                         "xtick.color": navy, "ytick.color": navy, "axes.edgecolor": "#cdd6dc"})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 4.9), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=.085, right=.98, top=.765, bottom=.19, wspace=.25)
    fig.text(.023, .917, "GraphQEC   /   Distance-7 color code", fontsize=17, weight="bold")
    fig.text(.023, .855, "Hu et al.  •  Fig. S1     |     [[37, 1, 7]]     |     ZX circuit, 7 rounds     |     Frozen TCd7 weights")
    ax.set_title("Published curve and local coverage", loc="left", fontsize=11, color=navy)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.scatter([float(r["p"]) for r in refs], [float(r["figure"]) for r in refs],
               marker="x", s=35, color=navy, label="Paper, 14 markers")
    ax.scatter([r["p"] for r in local], [r["rate"] for r in local], s=145, lw=2,
               facecolors="none", edgecolors=teal, label="Local inference, 2 markers")
    ax.set(xlim=(.0009, .00855), ylim=(1.5e-5, .07), xlabel="Physical error rate",
           ylabel="Logical error per round")
    ticks = [.001, .002, .003, .005, .0075]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xticklabels([str(t) for t in ticks])
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    ax.grid(alpha=.17)
    bx.set_title("Two local comparisons", loc="left", fontsize=11, color=navy)
    for y, r in zip([1, 0], local):
        p = r["p"]
        baseline = base[p]
        for offset, k, n, clr, label in (
                (.1, r["errors"], r["shots"], teal, "GraphQEC"),
                (-.1, int(baseline["errors"]), int(baseline["shots"]), brown, "Concat-Matching")):
            rate, se = estimate(k, n, 7)
            bx.errorbar(rate, y+offset, xerr=3*se, fmt="o", color=clr, capsize=4,
                        label=label if y else None)
            bx.text(rate+.003, y+offset, f"{rate:.5f}", va="center", fontsize=9, color=clr)
    bx.set(yticks=[1, 0], yticklabels=["0.005", "0.0075"], ylim=(-.4, 1.38),
           xlabel="Logical error per round", xlim=(0, .073))
    bx.legend(loc="upper right", frameon=False, fontsize=9)
    bx.grid(axis="x", alpha=.2)
    fig.text(.023, .035, "Bars show three local standard errors. The agreement test uses combined uncertainty. Only p = 0.0075 is new.", fontsize=9)
    fig.savefig(folder/"comparison.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    plot(p.parse_args().folder)
