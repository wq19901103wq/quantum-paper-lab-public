"""Plot the change of PSF window at fixed input frames, with signed errors."""

import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def plot(folder):
    variance = rows(folder / "comparison.csv")
    rates = rows(folder / "rates.csv")
    colors = ["#b64829", "#006e76"]
    styles = ("o", "s")
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.6))
    fig.subplots_adjust(
        top=0.81, left=0.10, right=0.97, hspace=0.5, wspace=0.27, bottom=0.11
    )
    fig.suptitle("Does a wider fit recover the published curves?", fontsize=16, y=0.99)
    fig.legend(
        handles=[
            Line2D([], [], c="#343844", ls="--", label="Paper"),
            *[
                Line2D([], [], c=c, marker=mk, label=f"GN {n} × {n}")
                for c, mk, n in zip(colors, styles, [41, 81])
            ],
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.938),
        frameon=False,
        ncol=3,
    )
    for i, (kind, label) in enumerate(
        [("empty", "Empty sites"), ("occupied", "Occupied sites")]
    ):
        for j, (method, color, mark) in enumerate(
            zip(("gn_paper", "gn81"), colors, styles)
        ):
            records = [
                r for r in variance if r["method"] == method and r["kind"] == kind
            ]
            x = [int(r["ms"]) for r in records]
            ax = axes[0, i]
            if j == 0:
                ax.plot(
                    x,
                    [float(r["source"]) for r in records],
                    c="#343844",
                    ls="--",
                    lw=1.5,
                    zorder=3,
                )
            ax.plot(
                x,
                [float(r["simulated"]) for r in records],
                c=color,
                marker=mark,
                lw=1.2,
                ms=4,
            )
            ax.set_title(f"Fig. 10   {label}", loc="left", fontsize=11)
            ax.set_ylabel("Variance (electrons²)")
            records = [r for r in rates if r["method"] == method]
            key = ["fp", "fn"][i]
            ax = axes[1, i]
            x = [int(r["ms"]) for r in records]
            if j == 0:
                ax.plot(
                    x,
                    [float(r[key + "_source"]) for r in records],
                    c="#343844",
                    ls="--",
                    lw=1.5,
                    zorder=3,
                )
            ax.plot(
                x,
                [float(r[key]) or float("nan") for r in records],
                c=color,
                marker=mark,
                lw=1.2,
                ms=4,
            )
            ax.set_yscale("log")
            ax.set_xticks(x)
            ax.set_title(
                "Fig. 11   " + ["False positives", "False negatives"][i],
                loc="left",
                fontsize=11,
            )
            ax.set_ylabel("Error rate")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlabel("Exposure (ms)")
        ax.grid(axis="y", lw=0.55, alpha=0.3)
    fig.savefig(folder / "comparison.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
