"""Draw new binary grids and the signed occupancy residual from the cell table."""

import csv
from pathlib import Path
import sys
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Rectangle, Patch


def plot(folder):
    with (folder / "comparison.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.8))
    fig.subplots_adjust(top=0.8, bottom=0.2, left=0.02, right=0.98, wspace=0.1)
    fig.suptitle("AtomFlow    /    24 × 24 lattice    /    38 moves", fontsize=15)
    for ax, key, title in zip(
        axes,
        ["initial", "paper", "result", "delta"],
        ["Input · 289", "Fig. 7b · 247", "Simulation · 252", "Difference · 27 sites"],
    ):
        grid = [[0] * 24 for _ in range(24)]
        for row in rows:
            grid[int(row["row"])][int(row["column"])] = int(row[key])
        palette = (
            ["#c95420", "#f1f3f5", "#007d79"]
            if key == "delta"
            else ["#f1f3f5", "#254569"]
        )
        ax.imshow(grid, cmap=ListedColormap(palette), interpolation="nearest")
        ax.add_patch(
            Rectangle((3.5, 1.5), 16, 20, fill=False, edgecolor="#986519", lw=1.7)
        )
        ax.set_title(title, fontsize=11)
        ax.set_axis_off()
    fig.legend(
        handles=[
            Patch(
                facecolor="none", edgecolor="#986519", label="Target region · 320 sites"
            ),
            Patch(color="#c95420", label="Paper only · 11"),
            Patch(color="#007d79", label="Simulation only · 16"),
        ],
        ncol=3,
        loc="lower center",
        frameon=False,
        bbox_to_anchor=(0.5, 0.035),
    )
    fig.savefig(folder / "comparison.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
