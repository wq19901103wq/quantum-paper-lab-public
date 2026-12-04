"""Plot saved full-training and final Born-environment comparisons; no sampling."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "measurement-ghz4-cpl06-20261103"
OUT = HERE / "final-comparison"
data = json.loads((OUT / "comparison.json").read_text())
fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), layout="constrained")
colors = {"original": "#8a657e", "retrained": "#147d92"}

for directory, label, color in ((OLD, "Original training (S4/S5)", colors["original"]),
                                (HERE, "Retraining (Born exact)", colors["retrained"])):
    rows = [json.loads(s) for s in (directory / "progress.jsonl").read_text().splitlines()]
    x, y = np.array([[r["update"], r["fidelity"] * 100] for r in rows]).T
    axes[0].plot(x, y, alpha=.2, color=color, lw=.7)
    kernel = np.ones(5) / 5
    axes[0].plot(np.convolve(x, kernel, "valid"), np.convolve(y, kernel, "valid"),
                 label=label, color=color, lw=1.7)
axes[0].axhline(50, color="gray", ls=":", lw=1)
axes[0].set(title="Training batches (512 episodes)", xlabel="PPO updates",
            ylabel="GHZ fidelity (%)", ylim=(0, 100), xlim=(0, 20000))
axes[0].legend(fontsize=8, loc="upper left")

seeds = [100042, 200042, 300042]
for shift, label, legend in ((-.12, "original", "Original policy"), (.12, "retrained", "Retrained policy")):
    rows = [data["policies"][label][str(s)] for s in seeds]
    axes[1].errorbar(np.arange(3)+shift, [r["fidelity_mean"]*100 for r in rows],
                     yerr=[r["fidelity_se"]*100 for r in rows], fmt="o", capsize=3,
                     color=colors[label], label=legend)
axes[1].axhline(50, color="gray", ls=":", lw=1, label="Zero feedback: 50%")
axes[1].axhline(99.79, color="#bc7d28", ls="--", lw=1, label="Paper: 99.79%*")
axes[1].set(title="Final policies in the Born environment", xlabel="Evaluation seed (1,000 episodes each)",
            ylabel="Mean fidelity (%)", ylim=(0, 105), xlim=(-.5, 2.5), xticks=range(3),
            xticklabels=[str(s) for s in seeds])
axes[1].legend(fontsize=8, loc="upper right", bbox_to_anchor=(1, .88))

for label, legend in (("original", "Original policy"), ("retrained", "Retrained policy")):
    path = np.r_[1., data["policies"][label]["100042"]["p0_after_measure_by_step"]]
    axes[2].plot(np.arange(11)*.06, path*100, marker="o", ms=3,
                 color=colors[label], label=legend)
axes[2].axhline(50, color="gray", ls=":", lw=1, label="GHZ target population")
axes[2].set(title="Population of |0000> (seed 100042)", xlabel=r"$\gamma t$",
            ylabel="Mean population (%)", ylim=(0, 105), xlim=(0, .6))
axes[2].legend(fontsize=8, loc="lower left")
for ax in axes:
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(alpha=.12)
fig.suptitle("GHZ4: full retraining after the finite-step measurement correction", fontsize=13)
fig.supxlabel("Training curves are rollout statistics (5-record moving average). Error bars: test SE only.\n"
              "*Paper settings remain incompletely specified; one training seed, no checkpoint or trajectory selection.",
              fontsize=8)
for extension in ("png", "svg"):
    fig.savefig(OUT / f"comparison.{extension}", dpi=180)
