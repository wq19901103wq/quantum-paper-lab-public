"""Compare both public count tables against both physical circuits."""

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def plot(folder):
    rows = json.loads((folder / "metrics.json").read_text())["rows"]
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.2), layout="constrained")
    for ax, label, field in zip(
        axes, ["Initial release", "GitHub v2"], ["initial", "v2"]
    ):
        xs = [r["p"] * 100 for r in rows]
        for key, color, title in [
            ("exact_3000", "#bc5321", "Z code as released"),
            ("exact_restored", "#02695f", "Full circuit, Z readout"),
        ]:
            ax.plot(xs, [100 * r[key] for r in rows], lw=2, color=color, label=title)
        available = [r for r in rows if r[field] != None]
        ax.scatter(
            [r["p"] * 100 for r in available],
            [100 * r[field] for r in available],
            s=30,
            edgecolors="#192836",
            facecolors="white",
            label="Author counts",
            zorder=5,
        )
        ax.set(title=label, xlabel="Physical error (%)", ylim=(0, 7))
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis="y", alpha=0.25)
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].set_ylabel("Logical error per round (%)")
    axes[0].legend(frameon=False, fontsize=9)
    fig.suptitle("BP-OSD  /  [[7, 1, 3]] color code", fontsize=14)
    fig.savefig(folder / "comparison.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
