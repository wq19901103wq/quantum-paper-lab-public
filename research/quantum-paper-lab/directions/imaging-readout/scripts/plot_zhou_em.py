"""Plot the published and recomputed readout data for Zhou et al. Fig. 3."""

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from zhou_em import rows, posterior


def plot(folder):
    data = json.loads((folder / "metrics.json").read_text())
    fig, (fidelity, density) = plt.subplots(1, 2, figsize=(11.5, 4.95))
    fig.subplots_adjust(left=0.075, right=0.97, top=0.72, bottom=0.20, wspace=0.25)
    ink = "#172f42"
    colors = ("#076f69", "#ad4d19", "#4b58a6")
    fig.text(
        0.075,
        0.91,
        "Single-photon readout   /   Rabi-cycle fidelity and EM convergence",
        color=ink,
        weight="bold",
        size=15,
    )
    fig.text(
        0.075,
        0.835,
        "Zhou et al.   •   Fig. 3b–e   |   Public measurements, Harvard Dataverse V1   |   doi:10.7910/DVN/L9YIYC",
        color="#485d6a",
        size=10,
    )
    for ax in (fidelity, density):
        ax.spines[["right", "top"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.16)
    for j, tau in enumerate(["25ms", "12.5ms", "6ms"]):
        series = data["fidelity"][tau]
        label = tau.replace("ms", " ms")
        color = colors[j]
        for i, (key, marker) in enumerate(
            [("caption", "o"), ("first7", "s"), ("all8", "^")]
        ):
            fidelity.plot(
                i + 0.11 * (j - 1),
                100 * series[key]["mean"],
                color=color,
                marker=marker,
                markersize=6,
            )
        fidelity.axhline(100 * series["paper_mean"], color=color, alpha=0.7, ls="--")
        fidelity.text(
            2.18,
            100 * series["paper_mean"] + 0.02,
            label,
            fontsize=9,
            color=color,
            bbox=dict(facecolor="white", edgecolor="none", pad=1),
        )
    fidelity.set(xlim=(-0.35, 3.05), ylim=(98.72, 99.93), ylabel="Mean fidelity (%)")
    fidelity.set_xticks(
        [0, 1, 2], ["6 points\n≤ 40 µs", "7 points\n≤ 42 µs", "8 points\n≤ 49 µs"]
    )
    fidelity.axvspan(-0.32, 0.32, color="#d8e9e6", alpha=0.6)
    fidelity.set_title(
        "Dashed lines show the three published means",
        fontsize=10,
        loc="left",
        color=ink,
        pad=13,
    )
    c = rows("fig3c")
    grid = [float(r["ell_grid"]) for r in c]
    step = (grid[-1] - grid[0]) / (len(grid) - 1)
    counts = [int(r["state_count"]) for r in rows("fig3e") if r["state_count"]]
    for k, color in zip((0, 1, 10), colors):
        row = data["trajectory"][k]
        p, _ = posterior(
            counts, grid, data["dark_parameters"], (row["alpha"], row["beta"])
        )
        density.plot(grid, [v / step for v in p], color=color, label=f"m = {k}", lw=2)
        density.plot(
            grid[::4],
            [float(r[f"posterior_iteration_{k + 1}"]) for r in c[::4]],
            "o",
            mfc="white",
            mec=color,
            ms=4,
        )
    density.set(
        xlim=(0, 1),
        ylim=(0, None),
        xlabel="Bright-state occupation",
        ylabel="Posterior density",
    )
    density.legend(frameon=False, fontsize=9, ncol=1, loc="upper center")
    density.set_title(
        "Lines show EM from scratch, circles the published data",
        fontsize=10,
        loc="left",
        color=ink,
        pad=13,
    )
    fig.text(
        0.075,
        0.036,
        "Shaded region marks the caption rule.   •   Right panel shows 3 of 11 posteriors, with every fourth reference point drawn.",
        fontsize=9,
        color="#485d6a",
    )
    fig.savefig(folder / "comparison.png", dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
