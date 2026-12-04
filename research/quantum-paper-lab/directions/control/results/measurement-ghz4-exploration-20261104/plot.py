"""Plot the completed preset exploration study; no training or new sampling."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
run = json.loads((ROOT / "run.json").read_text())
assert run["status"] == "passed"
result = json.loads((ROOT / "comparison.json").read_text())
seeds = run["continuation_seeds"]
colors = {"normal": "#2879ac", "floor03": "#d65a31"}
names = {"normal": "Original sampling", "floor03": "Feedback std floor 0.3"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.fonttype": "none"})
fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.6), layout="constrained")

for seed, style in zip(seeds, ("-", "--")):
    for arm in colors:
        records = [json.loads(line) for line in
                   (ROOT / f"{arm}-{seed}" / "progress.jsonl").read_text().splitlines()]
        steps = [row["update"] for row in records]
        label = f"{names[arm]} / {seed}"
        axes[0, 0].plot(steps, [100 * row["fidelity"] for row in records],
                        style, color=colors[arm], label=label)
        std = np.asarray([row["std_by_channel"][:4] for row in records])
        axes[0, 1].plot(steps, std.mean(axis=1), style, color=colors[arm], label=label)
        axes[0, 1].fill_between(steps, std.min(axis=1), std.max(axis=1),
                                color=colors[arm], alpha=.08)
axes[0, 0].axhline(50, color="0.4", lw=1, ls=":")
axes[0, 0].set(title="A  Training batches (512 episodes each)",
                xlabel="Continuation update", ylabel="Terminal fidelity (%)")
axes[0, 0].legend(fontsize=8, loc="lower right")
axes[0, 1].axhline(.3, color="0.4", lw=1, ls=":")
axes[0, 1].set(title="B  Feedback exploration: mean and channel range",
                xlabel="Continuation update", ylabel="Gaussian standard deviation", ylim=(0, .35))

labels = ["frozen"] + [f"{arm}-{seed}" for seed in seeds for arm in colors]
ticks = ["Frozen\nstart"] + [f"{arm}\n{seed}" for seed in seeds for arm in colors]
x = np.arange(len(labels))
for rule, offset in (("normal", -.18), ("floor03", .18)):
    pooled = [result["policies"][label][rule]["pooled"] for label in labels]
    values = [100 * row["fidelity_mean"] for row in pooled]
    bars = axes[1, 0].bar(x + offset, values, width=.34,
                          yerr=[100 * row["fidelity_se"] for row in pooled],
                          capsize=3, color=colors[rule], label=names[rule])
    axes[1, 0].bar_label(bars, labels=[f"{v:.2f}" for v in values],
                         padding=6, fontsize=8, rotation=90)
axes[1, 0].axhline(50, color="0.4", lw=1, ls=":")
axes[1, 0].axhline(99.79, color="#7b4c99", lw=1, ls="--")
axes[1, 0].text(.02, .93, "Paper: 99.79% (settings not fully aligned)",
                 transform=axes[1, 0].transAxes, color="#7b4c99", fontsize=9)
axes[1, 0].set(title="C  Final policies under BOTH sampling rules",
                ylabel="Terminal fidelity (%)", ylim=(0, 105), xticks=x, xticklabels=ticks)
axes[1, 0].legend(loc="upper left", bbox_to_anchor=(0, .89), fontsize=8)

native = [result["policies"][label]["floor03" if label.startswith("floor03") else "normal"]["pooled"]
          for label in labels]
for key, label, marker, color in (
        ("p0000_mean", "P(0000)", "o", "#2879ac"),
        ("p1111_mean", "P(1111)", "s", "#d65a31"),
        ("coherence_abs_mean", "Mean |rho(0000,1111)|", "^", "#7b4c99")):
    axes[1, 1].plot(x, [row[key] for row in native], marker, color=color, label=label)
axes[1, 1].axhline(.5, color="0.4", lw=1, ls=":", label="Ideal GHZ: all three = 0.5")
axes[1, 1].set(title="D  Terminal states under each native sampling rule",
                ylabel="Mean probability / coherence (log scale)",
                yscale="log", ylim=(1e-12, 2), xticks=x, xticklabels=ticks)
axes[1, 1].legend(fontsize=8, loc="lower left")
for ax in axes.flat:
    ax.grid(axis="y", alpha=.15)
fig.suptitle("GHZ4: restoring exploration after a stalled full training run\n"
             "Born-exact measurement; original terminal reward; final update 1000; two continuation seeds", fontsize=13)
fig.supxlabel("Test: seeds 200042 and 300042, 1000 trajectories each. Error bars: trajectory SE only.\n"
              "Both continuation seeds share one trained start; this does not test prevention of early contraction.", fontsize=10)
for ext in ("png", "svg"):
    fig.savefig(ROOT / f"comparison.{ext}", dpi=170)
plt.close(fig)
