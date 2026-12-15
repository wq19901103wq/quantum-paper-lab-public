"""Plot both original theory lines, the stationary model and jump cross-checks."""

import csv
import json
from pathlib import Path
import sys
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def plot(directory):
    with (directory / "comparison.csv").open() as f:
        rows = list(csv.DictReader(f))
    info = json.loads((directory / "metrics.json").read_text())
    fig, axes = plt.subplots(
        2, 2, figsize=(10, 6.5), sharex="col", gridspec_kw={"height_ratios": (2, 1)}
    )
    fig.subplots_adjust(
        top=0.79, bottom=0.12, left=0.10, right=0.98, wspace=0.21, hspace=0.13
    )
    fig.suptitle(
        "One-atom laser   /   Constant phase, two cavity modes",
        x=0.10,
        y=0.975,
        ha="left",
        fontsize=16,
        weight="bold",
    )
    for col, panel in enumerate(("12c", "12d")):
        ax, diff = axes[:, col]
        points = [r for r in rows if r["panel"] == panel]

        def series(key):
            return [float(r[key]) for r in points]

        x = series("x")
        ax.set_title(f"Fig. {panel}    ·    {len(x)} vertices", loc="left", fontsize=11)
        ax.plot(x, series("paper"), ".-", color="#087866", label="Published theory")
        ax.plot(
            x, series("prediction"), color="#294c9c", lw=2.2, label="Stationary model"
        )
        for item in info["jump_checks"]:
            if item["x"] > x[-1]:
                continue
            ax.errorbar(
                item["x"],
                item["jumps"],
                yerr=item["stderr"],
                capsize=4,
                color="#bd421e",
                fmt="o",
                ms=5,
                label="Jump mean ± SE",
                zorder=3,
            )
        diff.plot(x, series("delta"), color="#603e7d", label="Model − theory")
        tol = info["tolerance"]
        diff.axhspan(-tol, tol, color="#c3951b", alpha=0.65, label="±2% axis span")
        diff.set_xlabel(r"Pump ratio  $x = 7I_3/(9I_4)$")
        ax.set_ylim(-0.0008, 0.025)
        diff.set_ylim(-0.001, 0.021)
        for a in (ax, diff):
            a.set_xlim(-x[-1] / 50, x[-1] * 1.03)
            a.grid(axis="y", color="#d8dfe7", lw=0.75)
            a.spines[["top", "right"]].set_visible(False)
            a.xaxis.set_major_locator(MaxNLocator(6))
    axes[0, 0].set_ylabel("Photons per mode")
    axes[1, 0].set_ylabel("Difference")
    handles, labels = zip(*(a.get_legend_handles_labels() for a in axes[:, 0]))
    fig.legend(
        sum(handles, []),
        sum(labels, []),
        loc="upper left",
        bbox_to_anchor=(0.09, 0.927),
        ncol=5,
        frameon=False,
        fontsize=9,
    )
    fig.savefig(directory / "comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
