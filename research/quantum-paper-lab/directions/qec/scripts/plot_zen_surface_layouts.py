"""Plot paper markers and simulations without filling unreadable points."""

import csv
import json
import numpy as np
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


def plot(folder):
    with (folder / "comparison.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, ((a, q), (r, c)) = plt.subplots(2, 2, figsize=(11.6, 8.7))
    fig.subplots_adjust(
        left=0.085, right=0.974, bottom=0.14, top=0.89, wspace=0.24, hspace=0.38
    )
    fig.suptitle(
        "Surface-17   /   Logical zero preparation                      Zen et al.   ·   Fig. 21",
        x=0.065,
        ha="left",
        weight="bold",
        size=14,
    )
    for ax, title in zip(
        (a, q, r),
        (
            "a    Acceptance",
            "b    Error after acceptance",
            "Grid error relative to Fig. 21b",
        ),
    ):
        ax.set(xscale="log", xlabel="Gate error probability")
        ax.set_title(title, loc="left", weight="bold", fontsize=11)
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    a.yaxis.set_major_formatter(PercentFormatter(1))
    q.set_yscale("log")
    r.axhline(0, c=".45", lw=1)
    r.yaxis.set_major_formatter(PercentFormatter(1))
    handles = []
    for tag, text, color, style, marker in (
        ("all", "Appendix M", "#006e75", "-", "o"),
        ("grid", "Fig. 8e", "#b33e26", "-", "v"),
        ("9_0.stim", "Grid 9_0 and 9_5", "#4b4c99", "--", None),
    ):
        for ax, panel in [(a, "21a"), (q, "21b")]:
            series = [
                row for row in rows if row["circuit"] == tag and row["panel"] == panel
            ]
            xs = [float(row["p"]) for row in series]
            if ax is q or tag != "9_0.stim":
                (line,) = ax.plot(
                    xs,
                    [float(row["exact"]) for row in series],
                    style,
                    lw=1.8,
                    label=text,
                    color=color,
                )
            valid = [row for row in series if row["paper"]]
            vx = [float(row["p"]) for row in valid]
            if marker:
                (points,) = ax.plot(
                    vx,
                    [float(row["paper"]) for row in valid],
                    marker,
                    color=color,
                    markerfacecolor="white",
                    ms=5,
                    mew=1.15,
                    label="Paper, " + ("all-to-all" if tag == "all" else "grid"),
                )
            if ax is q:
                handles.append(line)
                if marker:
                    handles.append(points)
                if tag != "all":
                    errors = [
                        float(row["delta"]) / float(row["paper"]) for row in valid
                    ]
                    r.plot(vx, errors, style, color=color, marker=".", lw=1.2, ms=6)
                    for row, x, delta in zip(valid, vx, errors):
                        if row["passed"] == "False":
                            r.plot(
                                x, delta, "o", color=color, mfc="none", ms=9, mew=1.2
                            )
    r.text(
        0.04,
        0.95,
        "Rings mark 4 out-of-band centers",
        va="top",
        transform=r.transAxes,
        size=9,
        color="#933420",
    )
    r.set_ylim(top=0.35)
    data = json.loads((folder / "metrics.json").read_text())
    p = np.linspace(0.18, 10**-0.5, 201)

    def rate(name):
        d = data[name]["fault_paths"]

        def poly(key):
            return np.polynomial.polynomial.polyval(
                p / (1 - p), np.array(d[key], dtype=float)
            )

        return poly("accepted_failed_k") / poly("accepted_k")

    c.set_title(
        "Grid minus all-to-all error at high noise",
        loc="left",
        weight="bold",
        fontsize=11,
    )
    c.grid(alpha=0.2)
    c.spines[["top", "right"]].set_visible(False)
    c.set(xlabel="Gate error probability", ylabel="Difference (percentage points)")
    c.axhline(0, c=".45", lw=1)
    for tag, color, style in (("grid", "#b33e26", "-"), ("9_0.stim", "#4b4c99", "--")):
        c.plot(p, 100 * (rate(tag) - rate("all")), style, color=color, lw=1.8)
    t = sum(data["grid"]["error_vs_full"]["crossing_p"]) / 2
    c.scatter(t, 0, c="#b33e26", s=35, zorder=5)
    c.annotate(
        f"Crossing at p = {t:.5f}",
        xy=(t, 0),
        xytext=(0.184, 0.25),
        arrowprops=dict(arrowstyle="->", color="#933420"),
        color="#933420",
        size=10,
    )
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=5,
        frameon=False,
        bbox_to_anchor=(0.5, 0.02),
    )
    fig.savefig(folder / "comparison.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
