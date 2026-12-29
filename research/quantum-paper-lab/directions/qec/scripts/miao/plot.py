"""Selected FER and degeneracy comparisons. Lines are vector readings, dots are new runs."""

import csv
from pathlib import Path
import sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


def draw(folder):
    with (folder / "comparison.csv").open() as f:
        records = list(csv.DictReader(f))
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#becad4",
            "text.color": "#1f3347",
            "axes.labelcolor": "#394c5f",
            "xtick.color": "#394c5f",
            "ytick.color": "#394c5f",
            "legend.frameon": False,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.5))
    fig.subplots_adjust(
        left=0.08, right=0.977, top=0.83, bottom=0.105, wspace=0.22, hspace=0.53
    )
    fig.text(
        0.08, 0.94, "Redundant checks and learned decoding", weight="bold", size=20
    )
    fig.text(
        0.08,
        0.90,
        "Miao et al. (2025)     /     Figures 6, 8, 9 and 10",
        color="#536474",
        size=11,
    )
    fig.legend(
        handles=[
            Line2D([], [], color="#34495e", label="Paper"),
            Line2D([], [], color="#34495e", marker="o", ls="", label="Simulation"),
        ],
        loc="upper right",
        bbox_to_anchor=(0.98, 0.934),
        ncol=2,
    )
    colors = {
        "BP4": "#5d6f91",
        "OBP4": "#b35312",
        "opt": "#98468b",
        "NOBP4": "#00836c",
        "NOBP64": "#2868be",
        "NBP4": "#b35312",
        "MWPM": "#333b4a",
    }
    panels = [
        ("A   GB-A3    /    32 vs 6 iterations", "A3", [(6, "BP4"), (6, "OBP4")]),
        (
            "B   Toric d = 8    /    matching baseline",
            "d8",
            [(9, "NBP4"), (9, "NOBP4"), (9, "MWPM")],
        ),
        (
            "C   Toric d = 10    /    iteration budget",
            "d10",
            [(8, "opt"), (9, "NOBP4"), (9, "NOBP64")],
        ),
        (
            "D   Toric d = 10    /    degenerate recoveries",
            "d10",
            [(10, "BP4"), (10, "NBP4"), (10, "NOBP4")],
        ),
    ]
    for ax, (title, code, series) in zip(axes.flat, panels):
        ax.set_title(title, loc="left", pad=12, fontsize=12, fontweight="bold")
        ax.grid(axis="y", color="#dfe6eb", lw=0.7)
        ax.set_axisbelow(True)
        for f, m in series:
            rows = [
                r
                for r in records
                if r["fig"] == str(f) and r["code"] == code and r["method"] == m
            ]
            x = [float(r["x"]) for r in rows]
            y = [float(r["paper"]) for r in rows]
            ax.plot(
                x,
                y,
                color=colors[m],
                lw=1.6,
                label={
                    "opt": "OBP4-opt (25)",
                    "NOBP64": "NOBP4 (64)",
                    "NOBP4": "NOBP4 (18)",
                }.get(m, m),
            )
            for xi, r in zip(x, rows):
                assert r["diagnostic"] != "short"
                ax.scatter(
                    xi,
                    float(r["measured"]),
                    s=21 if f == 10 else 28,
                    marker="o",
                    facecolor=colors[m],
                    edgecolor="white",
                    linewidth=0.6,
                    zorder=5,
                )
        if f != 10:
            ax.set_yscale("log")
            ax.set_ylabel("Frame error rate")
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
            ax.set_xlabel("Physical error rate")
            if code == "A3":
                ax.set_xscale("log")
                ax.set_xticks(
                    [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1],
                    ["0.1%", "0.2%", "0.5%", "1%", "2%", "5%", "10%"],
                )
            else:
                ax.set_xticks(
                    [0.015, 0.045, 0.075, 0.105, 0.135, 0.15],
                    ["1.5%", "4.5%", "7.5%", "10.5%", "13.5%", "15%"],
                )
        else:
            ax.set_xlabel("Pauli error weight")
            ax.set_ylabel("Type II / all successes")
            ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.legend(loc="upper left", fontsize=9, handlelength=1.5, borderaxespad=0.3)
    fig.text(
        0.08,
        0.019,
        "Panel B uses either-sector failure for MWPM. Panel D uses 3,000 shared samples per weight.",
        color="#536474",
    )
    fig.savefig(folder / "curves.png", dpi=154)
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
