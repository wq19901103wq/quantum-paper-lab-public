"""Plot only the archived measurements and calculations. Never bridge missing points."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER, MODEL = "#075985", "#be452c"


def draw(source, output):
    with source.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    chain = "tau" in rows[0]
    fig, axes = plt.subplots(2, 1, figsize=(9.4, 6.3), layout="constrained")
    for i, ax in enumerate(axes):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.19)
        if chain:
            task = ("STM", "PC")[i]
            points = [r for r in rows if r["task"] == task]
            for j, tau in enumerate((1, 2, 4, 8, 16, 32, 64)):
                group = sorted((r for r in points if float(r["tau"]) == tau),
                               key=lambda r: int(r["v"]))
                assert [int(r["v"]) for r in group] == [1, 2, 5, 10, 25, 50]
                for key, color, mark, name in (("paper", PAPER, "o", "Paper"),
                                                ("local", MODEL, "s", "Simulation")):
                    y = [float(r[key] or "nan") for r in group]
                    ax.plot([j*7+k for k in range(6)], y, color=color, marker=mark,
                            ms=4, lw=1.3, label=name if j == 0 else None)
            ax.set_xticks([7*k+2.5 for k in range(7)], [1, 2, 4, 8, 16, 32, 64])
            ax.set_ylabel(task + " capacity")
            ax.set_xlim(-1, 48)
        else:
            task = ("log_g", "T")[i]
            group = [r for r in rows if r["task"] == task and r["model"] == "N4"]
            x = [float(r["x"]) for r in group]
            for key, color, marker, name in (("paper", PAPER, "o", "Paper"),
                                              ("simulation", MODEL, "+", "Simulation")):
                ax.scatter(x, [float(r[key]) for r in group], marker=marker, c=color,
                           s=10 if key == "paper" else 26, linewidths=1, label=name)
            ax.set_ylabel((r"$\log_{10}\ g^{(2)}_{zz}(0)$", r"Transmission $T_{zz}$")[i])
        ax.margins(y=.14)
    fig.suptitle("Fig. 6   |   Five-spin open chain    •    Each group shows V = 1, 2, 5, 10, 25, 50"
                 if chain else "Supplementary Fig. 2   |   z-polarized drive and readout, with light shifts",
                 size=13, weight="bold")
    axes[0].legend(loc="upper left", ncol=2, frameon=True, bbox_to_anchor=(0, 1.22))
    axes[1].set_xlabel(r"Input interval $\tau\Delta$" if chain else r"Probe detuning $(\omega_p-\omega_0)/g_0$")
    fig.savefig(output, dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.source, args.output)
