"""Plot the S1 overlay and the BP-OSD discrepancy in units of standard error."""
import json
import sys
from pathlib import Path
import matplotlib.pyplot as plt

folder = Path(sys.argv[1])
rows = json.loads((folder/"metrics.json").read_text())["rows"]
fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 4.65), layout="constrained")
for method, color in (("GraphQEC", "#00776b"), ("ConcatMatching", "#375b9d")):
    pts = [r for r in rows if r["method"] == method]
    xs = [r["p"]*100 for r in pts]
    left.plot(xs, [r["local"]*100 for r in pts], lw=2, color=color, label=method+" replay")
    left.scatter(xs, [r["s1"]*100 for r in pts], facecolors="white", edgecolors=color,
                 s=27, label=method+" S1", zorder=3)
left.set(title="A   Distance 3  |  Figure S1", ylabel="Logical error per round (%)")
bp = [r for r in rows if r["method"] == "BPOSD"]
right.axhspan(-3, 3, facecolor="#edf3f6")
right.axhline(0, color="#94a2ae", lw=1)
for name, label, color, mark in (("original", "Initial release", "#b84824", "o"),
                                 ("v2", "GitHub v2", "#375b9d", "s"),
                                 ("local", "Replay", "#00776b", "^")):
    right.plot(xs, [r["z_"+name] for r in bp], color=color, marker=mark, ms=4, label=label)
right.set(title="B   BP-OSD  |  Z checks", ylabel="Departure from exact model (standard errors)")
for ax in (left, right):
    ax.set_xlabel("Physical error probability (%)")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=.2)
    ax.spines[["top","right"]].set_visible(False)
fig.savefig(folder/"comparison.png", dpi=150)
