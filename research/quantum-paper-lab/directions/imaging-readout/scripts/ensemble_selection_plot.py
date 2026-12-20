"""Plot per-seed RMSE and the released ensemble's posterior comparison."""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from ensemble_selection import DELTA, PLANS, SEEDS, read, posterior_metrics


def plot(root):
    metrics = read(root/"metrics.json")
    colors = ["#525964", "#007672", "#a85620", "#4758ae"]
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.6), layout="constrained")
    for ax, condition, title in zip(axes[0], PLANS, ["3   Clean", "4   Time jitter", "5   Label noise"]):
        rows = metrics["primary"][condition]
        for i, key in enumerate(["reference", *map(str, SEEDS)]):
            if rows[key]["ensemble"] is None:
                ax.plot(0, rows[key]["single"]["rmse"], "x", color=colors[i], ms=8, mew=2)
                ax.text(.05, .96, "260122: ensemble failed", transform=ax.transAxes, va="top", color=colors[i])
                continue
            values = [rows[key][m]["rmse"] for m in ("single", "ensemble")]
            ax.plot([0, 1], values, "o-", color=colors[i], lw=1.8, ms=5, label=key if i else "Released")
            if values[1] > 1:
                ax.annotate(f"{values[1]:,.2f}", (1, values[1]), xytext=(-6, 0),
                            textcoords="offset points", ha="right", va="center", color=colors[i])
        if max(r["ensemble"]["rmse"] for k,r in rows.items() if k not in ("across_seeds", "original_completed_seeds") and r["ensemble"]) > 1:
            ax.set_yscale("log")
        else:
            ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.set(xticks=[0,1], xticklabels=["Single", "Ensemble"], xlim=(-.2, 1.2))
        ax.set_title(title, loc="left", weight="bold")
        ax.margins(y=.22)
    axes[0,0].set_ylabel("Mean pointwise RMSE  (lower is better)")
    axes[0,0].legend(frameon=False, fontsize=9, loc="upper left", ncol=1)
    zoom = axes[0,0].inset_axes([.68, .245, .28, .25])
    for i, key in enumerate(["reference", *map(str, SEEDS)]):
        row = metrics["primary"]["clean"][key]
        values = [row[m]["rmse"] for m in ("single", "ensemble")]
        if values[1] > 1:
            continue
        zoom.plot([0,1], values, "o-", ms=3, color=colors[i])
    zoom.set(xlim=(-.12, 1.12), ylim=(.171, .181), xticks=[0,1],
             xticklabels=["Single","Ensemble"], yticks=[.172,.176,.18])
    zoom.tick_params(labelsize=8)
    a = np.load(root/"author.npz")
    markers = read(root/"markers.json")
    _, d = posterior_metrics(a, markers, a["crb"])
    ax = axes[1,0]
    ax.set_title("9   Posterior overlap", loc="left", weight="bold")
    ax.plot(DELTA, d["random"], color=colors[2], label="Random 100")
    ax.plot(DELTA, d["first"], color=colors[1], label="First 100")
    ax.scatter(DELTA, d["fig9"], s=27, facecolors="none", edgecolors=colors[0], label="Paper")
    ax.set(xlabel=r"Detuning $\Delta/\gamma$", ylabel="Mean fidelity")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    for ax, y, px, title in zip(axes[1,1:], ["first","calibration"], ["first_fig10_px","calibration_fig10_px"],
                                ["10   Fidelity", "10   Calibration score"]):
        ax.set_title(title, loc="left", weight="bold")
        for mask, label, style, color in [
                (d[px] <= 17, "Within marker", "o", colors[1]),
                (d[px] > 17, "Outside", "X", colors[2]),
                (np.isnan(d[px]) & (DELTA > 0), "Hidden", "+", colors[3])]:
            if mask.any():
                ax.scatter(d["crb"][mask], d[y][mask], marker=style, color=color,
                           s=48 if style != "o" else 24, label=label)
        ax.set_xlabel("Unbiased standard deviation bound")
        ax.legend(frameon=False, fontsize=9)
    for ax in axes.flat:
        ax.spines[["right","top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.set_axisbelow(True)
    fig.suptitle("Anteneh v4    /    Fresh training (top) and released weights (bottom)", fontsize=15)
    fig.savefig(root/"comparison.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    plot(parser.parse_args().folder)
