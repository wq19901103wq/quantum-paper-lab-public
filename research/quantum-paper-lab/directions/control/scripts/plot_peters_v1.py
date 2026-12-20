"""Show Peters v1 paper points next to the independent simulations."""
import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D
import numpy as np

from prepare_peters_v1 import MODELS, FORCE, ROOT

LABELS = ("Simulation MLP", "Experimental MLP", "Differentiator", "MLP with noise")
COLORS = ("#0068aa", "#c64814", "#12805e", "#894494")
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
                     "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.edgecolor": "#85929b", "axes.labelcolor": "#253958"})


def sweeps(folder):
    with (folder/"points.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(4, 2, figsize=(11.8, 12.4), sharex="col")
    fig.suptitle("Single-atom cooling   /   4,000 episodes per setting", x=.075, ha="left",
                 fontsize=17, weight="bold", y=.987)
    keys = [Line2D([], [], color=c, lw=2, label=s) for c, s in zip(COLORS, LABELS)]
    for style, label in [("o", "Paper"), ("-", "New run"), ("x", "Outside 3 SE"), ("v", "Missing")]:
        keys.append(Line2D([], [], color="#263651", marker=None if style == "-" else style,
                           ls="-" if style == "-" else "", markerfacecolor="none", label=label))
    fig.legend(handles=keys, bbox_to_anchor=(.07, .957), loc="upper left", ncol=4, frameon=False)
    for i, panels in enumerate([("3a", "3b"), ("4a", "4d"), ("4b", "4e"), ("4c", "4f")]):
        for j, panel in enumerate(panels):
            ax = axes[i, j]
            ax.set_title(f"Fig. {panel}", fontsize=10)
            ax.grid(True, color="#e7ecf0", linewidth=.7)
            for m, c in zip(MODELS, COLORS):
                items = [r for r in rows if r["panel"] == panel and r["model"] == m]
                if not items:
                    continue
                x, y, z = (np.array([float(r[k]) for r in items]) for k in ("x", "PDF", "local"))
                state = np.array([r["status"] for r in items])
                z[np.isin(state, ["neither", "missing"])] = np.nan
                good = np.isfinite(z)
                ax.plot(x[good], z[good], c=c, lw=1.65)
                ax.plot(x, y, ls="", marker="o", ms=4.5, mec=c, mfc="white")
                out, missing = state == "outside", state == "missing"
                ax.plot(x[out], z[out], "x", c=c, ms=6)
                ax.plot(x[missing], y[missing], "v", c=c, ms=7)
            if i < 2:
                ax.set_ylim(-.04, 1.04)
            if i == 3:
                ax.set_xlabel(("Probe detuning (MHz)", "Photon count")[j])
            if not j:
                ax.set_ylabel(("Survival", "Survival", "Cooling time (μs)", "Energy (μK)")[i])
    fig.subplots_adjust(top=.875, bottom=.055, left=.08, right=.985, hspace=.26, wspace=.15)
    fig.savefig(folder/"comparison.png", dpi=155)
    plt.close(fig)


def force(folder):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    fig.suptitle("Effective friction   /   40,000 trajectories per controller",
                 x=.07, ha="left", fontsize=17, weight="bold", y=.97)
    with np.load(folder/"paper.npz") as pdf, np.load(folder/"local.npz") as new:
        norm = LogNorm(1, max(pdf["hist"].max(), new["hist"].max()))
        for i, model in enumerate(FORCE):
            idx = MODELS.index(model)
            for j, data in enumerate([pdf, new]):
                ax = axes[i, j]
                ax.set_facecolor("#101529")
                im = ax.imshow(data["hist"][i].T, origin="lower", aspect="auto",
                               extent=[*pdf["bounds"][i], -450, 450], norm=norm,
                               interpolation="nearest", cmap="inferno")
                if j == 0:
                    ax.set_ylabel(LABELS[idx]+"\nAcceleration (m/s²)")
                if i == 0:
                    ax.set_title(["PDF density estimate", "New run"][j])
            ax = axes[i, 2]
            ax.grid(True, color="#e7ecf0")
            ax.plot(*pdf[model].T, "o", mfc="white", mec="#354052", ms=4, label="PDF")
            ax.plot(*new["curves"][i, :, :2].T, color=COLORS[idx], lw=2, label="New run")
            ax.set_ylim(-450, 450)
            if not i:
                ax.set_title("Mean acceleration")
                ax.legend(frameon=False, loc="upper right")
    for ax in axes[1]:
        ax.set_xlabel("Velocity (m/s)")
    fig.subplots_adjust(top=.845, left=.075, right=.905, bottom=.095, hspace=.19, wspace=.23)
    fig.colorbar(im, cax=fig.add_axes([.925, .13, .012, .69]), label="Counts per bin")
    fig.savefig(folder/"friction.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT)
    args = parser.parse_args()
    sweeps(args.folder)
    force(args.folder)
