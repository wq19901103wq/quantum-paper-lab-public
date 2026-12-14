"""Plot either archived comparison, with original axis units."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot(source, output):
    with source.open(encoding="utf-8") as stream:
        data = list(csv.DictReader(stream))
    timer = "delay" in data[0]
    fig, axes = plt.subplots(2 if timer else 1, 2, figsize=(10, 6.3 if timer else 3.9),
                             layout="constrained", sharey=True)
    for ax, key in zip(axes.flat, ("1", "2", "5", "10") if timer else ("12a", "12b")):
        if timer:
            rows = [r for r in data if r["V"] == key and r["kind"] == "point"]
            title = f"V = {key}"
            x = [int(r["delay"]) for r in rows]
            ax.set(xlabel="Delay (steps)", ylim=(-.03, 1.05))
            ylabel = "Squared correlation"
        else:
            rows = [r for r in data if r["channel"] == "body_e4_g3"
                    and r["kappa_mhz"] == "4.2" and r["panel"] == key]
            title = f"Fig. {key}"
            x = [float(r["x"]) for r in rows]
            ax.set(xlabel="Pump ratio x", ylim=(-.00025, .0091))
            ylabel = "Mean cavity photon number"
        paper = [float(r["paper"]) for r in rows]
        local = [float(r["local"]) for r in rows]
        tol = float(rows[0]["limit" if timer else "tolerance"])
        ax.fill_between(x, [y-tol for y in paper], [y+tol for y in paper],
                        color="#9aaac8", alpha=.45, label="Tolerance")
        ax.plot(x, paper, color="#1c3556", lw=1.5, label="Paper")
        ax.plot(x, local, color="#c44524", lw=1.6, linestyle="--", label="Simulation")
        if ax.get_subplotspec().is_first_col():
            ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontsize=11, weight="bold")
        ax.grid(alpha=.16)
        ax.margins(x=.01)
        ax.spines[["top", "right"]].set_visible(False)
    axes.flat[0].legend(frameon=False, fontsize=9, loc="upper right" if timer else "lower right")
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(args.source, args.output)
