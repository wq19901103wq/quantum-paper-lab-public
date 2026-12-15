"""Plot the exact five series used in Fig. 11 and the two simulated loadings."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D


def plot(folder):
    with (folder / "comparison.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if int(r["plotted"])]
    fig, axes = plt.subplots(5, 2, figsize=(10, 11.7), sharex=True, sharey=True)
    fig.subplots_adjust(
        left=0.14, bottom=0.08, right=0.97, top=0.88, hspace=0.18, wspace=0.12
    )
    series = [
        ("Source table", "#192f49", "o", "-"),
        ("50% loading", "#008675", "s", "--"),
        ("55% loading", "#cc562d", "^", ":"),
    ]
    fig.text(
        0.06,
        0.963,
        "Site classification across exposures",
        fontsize=19,
        weight="bold",
        color="#182e43",
    )
    fig.text(
        0.06,
        0.938,
        "Winklmann et al.   /   Fig. 11     •     100 test images per exposure     •     Calibration on separate images",
        fontsize=10,
    )
    fig.legend(
        handles=[
            Line2D(
                [], [], label=n, color=c, marker=m, linestyle=s, markerfacecolor="white"
            )
            for n, c, m, s in series
        ],
        loc="upper left",
        bbox_to_anchor=(0.05, 0.932),
        frameon=False,
        ncol=3,
        fontsize=10,
    )
    for j, title in enumerate(
        ("False positives  /  empty sites", "False negatives  /  occupied sites")
    ):
        axes[0, j].set_title(title, fontsize=12, loc="left", weight="bold", pad=10)
    for i, (col, name) in enumerate(
        zip(
            ("gns", "erNP", "rl2", "wiener10", "roi5"),
            ("GNS", "SR · NPR", "RL · 2", "Wiener · 10", "ROI · 5"),
        )
    ):
        for j, k in enumerate(("fp", "fn")):
            ax = axes[i, j]
            ax.set_yscale("log")
            ax.set_ylim(1e-5, 1)
            ax.set_yticks([1e-1, 1e-3, 1e-5])
            ax.set_xticks(range(5, 41, 5))
            ax.grid(axis="y", color="#d4dfe5", linewidth=0.7)
            ax.set_facecolor("#f6f9fb")
            ax.spines[:].set_visible(False)
            ax.tick_params(which="both", length=0, pad=4, labelsize=9)
            if not j:
                ax.set_ylabel(
                    name,
                    rotation=0,
                    labelpad=36,
                    fontsize=10,
                    weight="bold",
                    va="center",
                )
            for fill, field, (_, c, m, style) in zip(
                (0.5, 0.5, 0.55), ("source_", "empirical_", "empirical_"), series
            ):
                rs = [
                    r for r in rows if r["column"] == col and float(r["fill"]) == fill
                ]
                x = np.array([int(r["exposure_ms"]) for r in rs])
                y = np.array([float(r[field + k]) for r in rs])
                ax.plot(
                    x,
                    np.where(y > 0, y, np.nan),
                    ls=style,
                    color=c,
                    lw=1.6,
                    marker=m,
                    ms=5 if field == "source_" else 3.6,
                    mfc="white",
                )
                ax.scatter(
                    x[y == 0], np.full(sum(y == 0), 1.35e-5), marker="x", color=c, s=26
                )
    fig.supxlabel("Exposure time (ms)", fontsize=11, y=0.038)
    fig.text(
        0.14,
        0.013,
        "Log scale. A cross below the curves denotes zero observed errors and is excluded from log comparisons.",
        fontsize=9,
        color="#465966",
    )
    fig.savefig(folder / "comparison.png", dpi=160)
    plt.close(fig)


def plot_theory(folder):
    with (folder / "theory.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if int(r["ms"]) <= 40]
    fig, axes = plt.subplots(2, 3, figsize=(10, 6.4), sharex=True, sharey=True)
    fig.subplots_adjust(
        left=0.105, bottom=0.14, right=0.978, top=0.765, hspace=0.13, wspace=0.08
    )
    fig.text(
        0.055,
        0.928,
        "Where the classification curves diverge",
        fontsize=19,
        weight="bold",
        color="#182e43",
    )
    fig.text(
        0.055,
        0.874,
        "Winklmann et al.   /   Fig. 5      •      Equal class priors and the same density-crossing rule for both calculations",
        fontsize=10,
    )
    for j, (g, title) in enumerate(
        zip(
            ("NN", "SN", "AN"),
            ("No neighbours", "Half neighbourhood", "Full neighbourhood"),
        )
    ):
        axes[0, j].set_title(title, fontsize=11, pad=9, weight="bold")
        for i, k in enumerate(("fp", "fn")):
            ax = axes[i, j]
            rs = [r for r in rows if r["kind"] == k and r["group"] == g]
            x = [float(r["photons"]) for r in rs]

            def points(field):
                return [float(r[field]) for r in rs]

            ax.set_yscale("log")
            ax.set_facecolor("#f6f9fb")
            ax.grid(axis="y", color="#d4dfe5", linewidth=0.7)
            ax.spines[:].set_visible(False)
            ax.tick_params(which="both", length=0, pad=5, labelsize=9)
            ax.set_yticks([1e-1, 1e-3, 1e-5, 1e-7, 1e-9])
            ax.set_xticks([20, 40, 60, 80, 100])
            ax.plot(
                x,
                points("source"),
                "o",
                mfc="white",
                ms=7,
                mec="#192f49",
                mew=1.4,
                label="Published rate",
            )
            ax.plot(
                x,
                points("calculated"),
                lw=1.8,
                color="#008675",
                label="Published variances",
            )
            ax.plot(
                x,
                points("camera"),
                "--",
                lw=1.6,
                color="#cc562d",
                label="Local camera variances",
            )
            if j == 0:
                ax.set_ylabel(
                    ("False positives", "False negatives")[i], fontsize=11, labelpad=8
                )
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        loc="upper left",
        bbox_to_anchor=(0.045, 0.86),
        frameon=False,
        ncol=3,
    )
    fig.supxlabel("Photoelectrons per site", y=0.039, fontsize=11)
    fig.savefig(folder / "theory.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    directory = p.parse_args().directory
    plot(directory)
    plot_theory(directory)
