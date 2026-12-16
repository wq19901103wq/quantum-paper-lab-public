"""Render the Table 1 comparison, showing both the estimates and the sampling test."""

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt

METHODS = {
    "GraphQEC": ("#007c73", "GraphQEC"),
    "BPOSD": ("#b64a15", "BP-OSD"),
    "ConcatMatching": ("#4a59a1", "Concat-Matching"),
}


def plot(folder):
    rows = json.loads((folder / "metrics.json").read_text())["comparison"]
    if len(rows) != 15 or len({(r["d"], r["method"]) for r in rows}) != 15:
        raise ValueError("expected all 15 cells")
    fig, (ax, err) = plt.subplots(1, 2, figsize=(11, 4.6), width_ratios=(1.3, 1))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.76, bottom=0.17, wspace=0.28)
    fig.text(
        0.08,
        0.92,
        "Color-code decoding at p = 0.005",
        fontsize=16,
        fontweight="bold",
        color="#162633",
    )
    fig.text(
        0.08,
        0.84,
        "Hu et al.  •  Table 1  /  arXiv:2502.19971v2     |     Per-round logical error probability",
        fontsize=10,
        color="#465663",
    )
    for a in (ax, err):
        a.spines[["right", "top"]].set_visible(False)
        a.set_xticks([3, 5, 7, 9, 11])
        a.set_xlabel("Code distance")
        a.grid(axis="y", alpha=0.18)
        a.set_axisbelow(True)
    for j, (method, (color, label)) in enumerate(METHODS.items()):
        series = sorted(
            (r for r in rows if r["method"] == method), key=lambda r: r["d"]
        )
        d = [r["d"] for r in series]
        ax.plot(d, [r["initial"] for r in series], color=color, lw=1.5, label=label)
        ax.scatter(
            d,
            [r["local"] for r in series],
            color=color,
            edgecolor="white",
            linewidth=0.8,
            zorder=4,
        )
        err.scatter(
            [x + 0.25 * (j - 1) for x in d],
            [r["z"] for r in series],
            s=40,
            c=color,
            edgecolor="white",
            lw=0.8,
            zorder=4,
        )
    err.axhspan(-3, 3, color="#eaf2f5")
    err.axhline(0, color="#50697a", lw=1)
    for y in (-3, 3):
        err.axhline(y, color="#61727c", lw=1, ls="--")
    err.set_ylim(
        min(-3.5, min(r["z"] for r in rows) - 0.4),
        max(3.5, max(r["z"] for r in rows) + 0.4),
    )
    err.set_ylabel("Difference / combined standard error")
    ax.set_ylabel("Logical error per round")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper right", fontsize=9, frameon=False)
    fig.text(
        0.08,
        0.03,
        "Lines use the original release counts. Dots show the simulations. Dashed lines mark the ±3 SE limits.",
        fontsize=9,
        color="#465663",
    )
    fig.savefig(folder / "comparison.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
