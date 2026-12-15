"""Plot Fig. 9b and residuals from an existing zen_grid.py CSV."""
import csv
from pathlib import Path
import sys

from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter


def plot(source):
    with source.open() as f:
        rows = list(csv.DictReader(f))
    fig = Figure(figsize=(10, 4.65), layout="constrained")
    a, b = fig.subplots(1, 2)
    for ax in (a, b):
        ax.set_xscale("log")
        ax.set_xlabel("Gate error probability")
        ax.grid(alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    a.set_yscale("log")
    a.set_title("Logical error after acceptance", loc="left", weight="bold")
    a.set_ylabel("Logical error probability")
    b.set_title("Difference from Fig. 9b", loc="left", weight="bold")
    b.set_ylabel("Relative difference")
    b.yaxis.set_major_formatter(PercentFormatter(1))
    b.axhline(0, color="#5c6470", lw=1)
    for name, label, color, style in [
        ("msmt", "Stabilizer measurement", "#414d6b", "-"),
        ("flag", "Printed Fig. 8e", "#ba4b14", "--"),
        ("9_0.stim", "Author circuits 9_0 and 9_5", "#007864", "-"),
    ]:
        points = [r for r in rows if r["circuit"] == name]
        x, y, ref = ([float(r[k]) for r in points] for k in ("p", "exact", "paper"))
        a.plot(x, y, style, color=color, lw=1.7, label=label)
        if name != "flag":
            a.scatter(x, ref, s=23, marker="o" if name == "msmt" else "^",
                      edgecolor=color, facecolor="white", zorder=3)
        delta = [u/v-1 for u, v in zip(y, ref)]
        b.plot(x, delta, style, color=color, lw=1.7)
        for u, v, row in zip(x, delta, points):
            if row["within"] == "False":
                b.plot(u, v, "x", color=color, ms=7, mew=1.6)
    a.legend(loc="upper left", frameon=False, fontsize=9)
    b.text(.97, .06, "×  Outside original tolerance", transform=b.transAxes,
           ha="right", color="#ba4b14", fontsize=10)
    fig.supxlabel("Open symbols show paper readings. Lines show exact propagation at the same 20 points.",
                  size=10, color="#414d6b")
    fig.savefig(source.with_suffix(".png"), dpi=145)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
