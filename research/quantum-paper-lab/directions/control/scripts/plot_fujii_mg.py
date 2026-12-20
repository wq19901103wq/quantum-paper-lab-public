"""Plot the autonomous segment and 15-step embeddings from the saved CSV."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


def render(folder):
    a = np.genfromtxt(folder/"trajectories.csv", names=True, delimiter=",")
    metrics = json.loads((folder/"metrics.json").read_text())
    navy, teal, warn = "#172d48", "#007d7b", "#c24924"
    plt.rcParams.update({"font.size": 9, "text.color": navy, "axes.labelcolor": navy,
                         "xtick.color": navy, "ytick.color": navy, "axes.edgecolor": "#cdd6dc"})
    fig, grid = plt.subplots(6, 3, figsize=(12, 12),
                             gridspec_kw={"width_ratios": [4.6, 1, 1]})
    fig.subplots_adjust(left=.157, right=.98, top=.90, bottom=.078, wspace=.15, hspace=.22)
    fig.text(.025, .961, "Mackey–Glass   /   Autonomous prediction", fontsize=18, weight="bold")
    fig.text(.025, .932, "Fujii & Nakajima  •  Fig. 4c and Table II     |     Fixed V = 10     |     NMSE over all 2,000 steps")
    fig.legend([Line2D([], [], color=navy), Line2D([], [], color=teal),
                Line2D([], [], color=warn, ls="--")],
               ["Target", "Prediction", "First projected input"], loc="upper right",
               ncol=3, frameon=False, bbox_to_anchor=(.99, .983))
    for ax, title in zip(grid[0], ["First 1,000 autonomous steps", "Target", "Prediction"]):
        ax.set_title(title, fontsize=10, pad=8, color=navy)
    for i, row in enumerate(metrics["cases"]):
        key = f"mg{row['delay']}_{row['case']}_"
        true, pred = a[key+"target"], a[key+"output"]
        ax, left, right = grid[i]
        label = f"Delay {row['delay']}  /  {row['case']}"
        ax.text(-.24, .83, label, transform=ax.transAxes, fontsize=10, weight="bold")
        ax.text(-.24, .51, f"{row['qubits']} qubits\nNMSE {row['nmse']:.4f}", transform=ax.transAxes)
        ax.text(-.24, .17, f"{row['projections']} projected", transform=ax.transAxes,
                color=warn if row["projections"] else navy)
        for phase, data, color in ((left, true, navy), (right, pred, teal)):
            ax.plot(a["step"][:1000], data[:1000], color=color, lw=1, alpha=.88)
            phase.scatter(data[:-15], data[15:], s=.55, c=color, alpha=.65, linewidths=0)
            phase.set(xlim=(-.14, 1.15), ylim=(-.14, 1.15), xticks=[0, 1], yticks=[0, 1])
            phase.set_aspect("equal")
            phase.tick_params(labelleft=False)
        first = row["first_step"]
        if first and first <= 11000:
            ax.axvline(first, color=warn, lw=1, ls="--")
        ax.set(xlim=(10000, 11000), ylim=(-.14, 1.15), yticks=[0, .5, 1])
        ax.grid(color="#e5ebef", lw=.5)
        for panel in grid[i]:
            panel.tick_params(length=2, labelbottom=i == len(grid)-1)
    grid[-1, 0].set_xlabel("Time step")
    fig.text(.735, .04, "Delay plots  •  y(k) versus y(k + 15)")
    fig.text(.025, .013, "All predictions are raw. Only the next input is bounded. Case 17 / 4 first crosses the boundary after the displayed window.", fontsize=8)
    fig.savefig(folder/"comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    render(p.parse_args().folder)
