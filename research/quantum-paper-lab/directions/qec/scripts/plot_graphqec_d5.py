"""Plot the five Concat-Matching series and signed deviations in S1."""

import csv
import json
from pathlib import Path
import sys
import matplotlib.pyplot as plt

from graphqec_color import DATA


def plot(folder):
    with (DATA / "comparison.csv").open() as f:
        rows = [
            dict(
                d=3,
                p=float(r["p"]),
                local=float(r["local"]),
                initial=float(r["reference"]),
                z=float(r["z"]),
            )
            for r in csv.DictReader(f)
            if r["method"] == "ConcatMatching"
        ]
    rows.extend(
        r
        for r in json.loads((folder / "metrics.json").read_text())["rows"]
        if r["method"] == "ConcatMatching"
    )
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    b.axhspan(-3, 3, color="#d7e5ef", alpha=0.55)
    b.axhline(0, lw=0.9, color="#6b7785")
    for d, col in zip(
        (3, 5, 7, 9, 11), ("#003f5c", "#52619c", "#a43e77", "#ca5820", "#008477")
    ):
        pts = [r for r in rows if r["d"] == d]
        x = [r["p"] * 100 for r in pts]
        a.plot(x, [r["local"] for r in pts], color=col, lw=1.55, label=f"d = {d}")
        a.scatter(
            x,
            [r["initial"] for r in pts],
            facecolors="white",
            edgecolors=col,
            zorder=4,
            s=23,
        )
        b.plot(x, [r["z"] for r in pts], color=col, lw=1, marker="o", ms=3.7)
    for ax in (a, b):
        ax.set_xlabel("Physical error (%)")
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=0.2)
    a.set(
        yscale="log",
        ylabel="Logical error per round",
        title="Circles: original counts   /   Lines: simulation",
    )
    a.legend(frameon=False, fontsize=8)
    b.set(
        ylabel="Difference in pooled standard errors",
        ylim=(-4.5, 4.8),
        title="Pointwise comparison",
    )
    b.annotate(
        "d = 7, p = 0.0045",
        xy=(0.45, 3.789),
        xytext=(0.51, 3.6),
        arrowprops=dict(arrowstyle="->"),
        fontsize=9,
    )
    fig.suptitle("Concat-Matching  /  Figure S1", fontsize=14)
    fig.savefig(folder / "comparison.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
