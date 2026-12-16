"""Plot per-round comparisons beside the distribution of errors within a shot."""

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot(folder):
    m = json.loads((folder / "metrics.json").read_text())
    colors = ["#166c85", "#b95728", "#605898"]
    labels = ["BB72  GraphQEC", "BB72  BP-OSD", "BB144  BP-OSD"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.3), layout="constrained")
    for i, row in enumerate(m["comparisons"]):
        y = 2 - i
        a.plot([row["author"], row["local"]], [y, y], color="#8597a2", linewidth=2)
        a.scatter(
            row["author"],
            y,
            marker="D",
            s=58,
            facecolor="white",
            edgecolor="#222c37",
            zorder=3,
            label="Release counts" if i == 0 else None,
        )
        a.scatter(
            row["local"],
            y,
            s=29,
            color=colors[i],
            zorder=4,
            label="Simulation" if i == 0 else None,
        )
        a.annotate(
            f"{row['author']:.6f}",
            (row["author"], y),
            xytext=(0, 11),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
        a.annotate(
            f"{row['local']:.6f}",
            (row["local"], y),
            xytext=(0, -17),
            textcoords="offset points",
            ha="center",
            color=colors[i],
            fontsize=9,
        )
        h = m["histograms"][f"{row['code']}-{row['method']}"][1:]
        b.plot(
            range(1, 13),
            [x / sum(h) for x in h],
            marker="o",
            ms=4,
            lw=1.7,
            color=colors[i],
            label=labels[i],
        )
    a.set_yticks([2, 1, 0], labels)
    a.set(
        xlim=(0, max(max(x["author"], x["local"]) for x in m["comparisons"]) * 1.16),
        ylim=(-0.55, 2.55),
        xlabel="Error probability per logical bit and cycle",
    )
    a.set_title(
        "Table 1   /   80,000 shots per point", loc="left", fontweight="bold", pad=14
    )
    b.set_title(
        "Logical errors within a failed shot", loc="left", fontweight="bold", pad=14
    )
    b.set(
        xlabel="Incorrect logical bits out of 12", xticks=range(1, 13), ylim=(0, None)
    )
    b.set_yticks([0, 0.05, 0.10, 0.15, 0.20])
    b.yaxis.set_major_formatter(PercentFormatter(1.0, 0))
    for ax in (a, b):
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.19),
            frameon=False,
            ncol=3,
            fontsize=8.5,
        )
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x" if ax is a else "y", color="#dce3e6", linewidth=0.65)
    fig.savefig(folder / "comparison.png", dpi=165, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
