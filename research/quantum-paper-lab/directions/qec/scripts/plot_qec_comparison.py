"""Compare the archived BB72 version and surface-code seed studies to their sources."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def surface(rows):
    fig, axes = plt.subplots(3, 1, figsize=(9, 6.8), sharex=True, sharey=True)
    fig.subplots_adjust(hspace=.38, left=.105, right=.96, bottom=.13, top=.87)
    fig.suptitle("Logical plus state  /  Fig. 5: deviations across two seed sets", weight="bold")
    for ax, sample, title in zip(axes, ("old", "new", "combined"),
                                  ("First run", "Independent run", "Pooled counts")):
        data = [r for r in rows if r["sample"] == sample and r["figure"]]
        passed = sum(r["outside"] == "0" for r in data)
        ax.axhspan(-1, 1, color="#e5f2ef")
        ax.axhline(0, color="#728191", lw=.7)
        for flag, color in (("0", "#11667a"), ("1", "#c84c21")):
            pts = [r for r in data if r["outside"] == flag]
            ax.scatter([float(r["figure"]) for r in pts],
                       [float(r["delta"])/float(r["limit"]) for r in pts],
                       marker="o" if flag=="0" else "D", s=13 if flag=="0" else 27,
                       alpha=.65 if flag=="0" else 1., color=color, linewidths=0)
        ax.set_title(title, loc="left", size=11, weight="bold")
        ax.set_title(f"{passed} / {len(data)} within tolerance", loc="right", size=10)
        ax.set(xscale="log", ylim=(-1.46, 1.46), yticks=[-1,0,1])
    axes[1].set_ylabel("(Simulation − paper) / tolerance", labelpad=14)
    axes[2].set_xlabel("Logical error probability in the paper")
    fig.text(.53,.913, "Shading marks the allowed range. Orange diamonds are outside it. All legible points are shown.",
             ha="center", fontsize=9.5, color="#374858")
    return fig


def bb72(rows):
    main = [r for r in rows if r["kind"]=="locked"]
    pairs = [r for r in rows if r["kind"]=="pair"]
    fig, axes = plt.subplots(2, 1, figsize=(8.4, 6.4), sharex=True, height_ratios=[1.1,1])
    fig.subplots_adjust(left=.14, right=.96, hspace=.17, bottom=.125, top=.89)
    fig.suptitle("BB72  /  BP+OSD decoding over five rounds", weight="bold")
    x = [float(r["p"]) for r in main]
    def values(name):
        return [float(r[name]) for r in main]
    axes[0].plot(x, values("author_per_round"), "o-", label="Published counts", color="#11667a", lw=1.5)
    axes[0].plot(x, values("local_per_round"), "s--", label="Locked versions", color="#c84c21", ms=5)
    axes[0].set_ylabel("Error per logical bit per round")
    axes[0].yaxis.set_major_formatter(PercentFormatter(1))
    axes[0].legend(frameon=False, loc="upper left")
    for field, color, name in [("wide_3se", "#c2d5da","Upper"),("narrow_3se","#80afb9","Lower")]:
        axes[1].fill_between(x,[0]*len(x),[1000*v for v in values(field)],color=color, label=name+" bound on tolerance")
    axes[1].scatter(x, [1000*v for v in values("difference")], marker="s", color="#c84c21",
                    label="Locked versions", zorder=4, s=28)
    axes[1].scatter([float(r["p"]) for r in pairs], [1000*float(r["paper_difference_a"]) for r in pairs],
                    marker="o", edgecolors="#192940", facecolors="none", lw=1.3, s=70,
                    label="Other versions", zorder=5)
    axes[1].legend(frameon=False, ncol=2, fontsize=8.5, loc="upper left")
    axes[1].set_ylabel("Simulation − paper  (×10⁻³)")
    axes[1].set_xlabel("Physical error probability")
    axes[1].set_xticks(x)
    axes[1].xaxis.set_major_formatter(PercentFormatter(1, decimals=2))
    axes[1].set_ylim(bottom=0)
    return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paper", choices=("bb72","surface"))
    ap.add_argument("csv", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    with args.csv.open(newline="") as f:
        fig = (bb72 if args.paper=="bb72" else surface)(list(csv.DictReader(f)))
    for ax in fig.axes:
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="x", color="#718598", alpha=.15)
        ax.set_axisbelow(True)
    fig.savefig(args.output, dpi=145)
    plt.close(fig)
