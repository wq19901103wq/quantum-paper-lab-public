"""Plot the saved GHZ measurement comparison without training or new sampling."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


root = Path(__file__).resolve().parent
report = json.loads((root / "comparison.json").read_text())
policies = report["policies"]
labels = ["original", "s4_s5-20261104", "s4_s5-20261105", "born_exact-20261104", "born_exact-20261105"]
names = ["Original", "Legacy\nseed 1", "Legacy\nseed 2", "Exact\nseed 1", "Exact\nseed 2"]
colors = {"s4_s5": "#9b7052", "born_exact": "#247a99"}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), layout="constrained")
ax = axes[0]
for rule, offset, title in [("s4_s5", -.1, "S4/S5 evaluation"), ("born_exact", .1, "S3 Born evaluation")]:
    means = [100 * policies[label][rule]["pooled"]["fidelity_mean"] for label in labels]
    errors = [100 * policies[label][rule]["pooled"]["fidelity_se"] for label in labels]
    ax.errorbar(np.arange(5) + offset, means, yerr=errors, fmt="o", capsize=3,
                color=colors[rule], label=title)
ax.axhline(50, color="black", ls="--", lw=1, label="Zero feedback: 50%")
ax.set(xticks=np.arange(5), xticklabels=names, ylim=(45.5, 50.5), ylabel="Terminal fidelity (%)",
       title="Local view: mean ± test-trajectory SE")
ax.legend(fontsize=8, loc="lower left")
ax.grid(axis="y", alpha=.2)
ax = axes[1]
for label, rule, name, color, style in [
    ("original", "s4_s5", "Original / S4-S5", colors["s4_s5"], "--"),
    ("original", "born_exact", "Original / S3 Born", "#777777", "-"),
    ("born_exact-20261104", "born_exact", "Exact continuation 1 / S3 Born", "#247a99", "-"),
    ("born_exact-20261105", "born_exact", "Exact continuation 2 / S3 Born", "#519a61", "-")]:
    series = policies[label][rule]["pooled"]["p0_after_measure_by_step"]
    ax.plot(np.arange(11) * .06, 100 * np.r_[1., series], color=color, ls=style, marker=".", label=name)
ax.axhline(50, color="black", ls=":", lw=1, label="GHZ target: P(0000) = 50%")
ax.set(xlabel="Dimensionless time γt", ylabel="Mean P(0000) (%)", ylim=(47, 102),
       title="The final states still favor |0000⟩")
ax.legend(fontsize=8, loc="center left")
ax.grid(alpha=.2)
fig.suptitle("Finite-step measurement correction: two 200-update continuations", fontsize=13)
fig.supxlabel("Each policy: both preset test seeds, 2,000 trajectories. Paper fidelity: 99.79% (outside left zoom).\n"
              "SE excludes training variability. Right panel: after measurement; final point has no terminal measurement.", fontsize=9)
fig.savefig(root / "comparison.png", dpi=180)
fig.savefig(root / "comparison.svg")
