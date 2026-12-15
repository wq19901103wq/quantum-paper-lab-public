"""Compare Fisher predictions across all neighbours and both signal classes."""

import csv
import sys
from pathlib import Path
import matplotlib.pyplot as plt


def plot(folder):
    with (folder / "comparison.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if float(r["epsilon"]) == 1e-8]
    fig, axes = plt.subplots(3, 2, figsize=(11, 9))
    fig.subplots_adjust(
        left=0.10, right=0.966, bottom=0.078, top=0.815, wspace=0.22, hspace=0.37
    )
    fig.text(
        0.05,
        0.94,
        "From the camera model to classification error",
        fontsize=20,
        weight="bold",
        color="#192f49",
    )
    fig.text(
        0.05,
        0.90,
        "Winklmann et al.    /    Figs. 4–5      •      The fixed term is a reconstruction hypothesis. All predictions use the same PSF.",
        fontsize=10,
    )
    colors = ("#365888", "#01877c", "#bc5420")
    for col, (var, kind, title) in enumerate(
        [("empty_var", "fp", "Empty site"), ("occupied_var", "fn", "Occupied site")]
    ):
        for group, c in zip(("NN", "SN", "AN"), colors):
            for mode, style in (("fixed_dose", "-"), ("rate_dose", "--")):
                subset = [r for r in rows if r["group"] == group and r["mode"] == mode]
                for idx, key in ((0, var), (2, kind)):
                    pts = [r for r in subset if idx == 0 or int(r["ms"]) <= 40]
                    x = [float(r["photons"]) for r in pts]
                    ax = axes[idx, col]
                    if mode == "fixed_dose":
                        ax.scatter(
                            x,
                            [float(r[key + "_paper"]) for r in pts],
                            facecolor="white",
                            edgecolor=c,
                            s=30,
                        )
                    ax.plot(
                        x,
                        [float(r[key]) for r in pts],
                        color=c,
                        ls=style,
                        lw=1.5,
                        alpha=1 if style == "-" else 0.66,
                    )
            for mode, style in (("fixed", "--"), ("fixed_dose", "-")):
                rr = [r for r in rows if r["group"] == group and r["mode"] == mode]
                axes[1, col].plot(
                    [float(r["photons"]) for r in rr],
                    [float(r[var + "_delta"]) for r in rr],
                    ls=style,
                    color=c,
                    lw=1.3,
                )
        axes[0, col].set_title(
            title + "   /   variance (electrons²)", loc="left", weight="bold", fontsize=11
        )
        axes[1, col].set_title(
            "Fixed term   /   prediction minus source (electrons²)", loc="left", fontsize=10
        )
        axes[1, col].axhspan(-0.005, 0.005, color="#afdaca", alpha=0.55)
        axes[2, col].set_title(
            "False positive rate" if not col else "False negative rate",
            loc="left",
            weight="bold",
            fontsize=11,
        )
        axes[2, col].set_yscale("log")
        axes[2, col].set_xlabel("Photoelectrons per site")
    for ax in axes.flat:
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#d4dfe5", lw=0.65)
        ax.tick_params(which="both", length=0, labelsize=9, pad=5)
        ax.set_facecolor("#f6f9fb")
    for x, name, c in zip(
        (0.05, 0.24, 0.46),
        ("No neighbours", "Half neighbourhood", "Full neighbourhood"),
        colors,
    ):
        fig.text(x, 0.862, name, color=c, weight="bold", fontsize=10)
    fig.text(0.70, 0.862, "○   Source      —   Fixed + dose", fontsize=10)
    fig.text(
        0.10,
        0.012,
        "Dashed lines    •    Top and bottom: rate + dose.    Middle: fixed + nominal time.    Green band: ±0.005.",
        fontsize=9,
    )
    fig.savefig(folder / "comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
