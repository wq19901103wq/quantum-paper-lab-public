"""Plot this bounded diagnosis from saved results; no simulation or training."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


root = Path(__file__).resolve().parent
analysis = json.loads((root / "analysis.json").read_text())
continuation = json.loads((root / "continuation.json").read_text())
population_check = json.loads((root / "measurement-population.json").read_text())
manifest = json.loads((root / "run.json").read_text())
source = root.parents[1] / manifest["source"]
progress = [json.loads(line) for line in (source / "progress.jsonl").read_text().splitlines()]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.1), layout="constrained")

ax = axes[0, 0]
ax.plot([r["update"] for r in progress], [100 * r["fidelity"] for r in progress],
        color="#3377aa", lw=1, label="Training batch (512 episodes)")
ax.axhline(50, color="#777777", ls="--", label="Initial state / zero feedback")
ax.set(xscale="log", ylim=(10, 53), xlabel="PPO update", ylabel="Terminal fidelity (%)",
       title="A. Training approaches the initial-state score")
ax.legend(fontsize=8, loc="lower right")

ax = axes[0, 1]
rows = population_check["rows"]
intervals = [r["measurement_interval"] for r in rows]
ax.plot(intervals, [100 * r["mean_population_shift"] for r in rows], "o-",
        color="#bb6633", label="Published S4/S5 approximation")
ax.axhline(0, color="#777777", ls="--", label="Exact diagonal measurement")
ax.set(xscale="log", ylim=(-.04, 1.2), xticks=intervals, xticklabels=intervals,
       xlabel="Single measurement interval (same input state and alpha)",
       ylabel="Shift in mean P(0000) (percentage points)",
       title="B. Finite-step approximation favors initial population")
ax.legend(fontsize=8)

ax = axes[1, 0]
scales = [0, .25, .5, 1]
ax.plot(scales, [100 * analysis["interventions"][f"beta1_alpha{s:g}"]["fidelity_mean"]
                 for s in scales], "o-", color="#3377aa")
ax.axhline(50, color="#777777", ls="--")
ax.set(ylim=(44.5, 50.5), xticks=scales, xlabel="Measurement-amplitude multiplier (fixed beta)",
       ylabel="Terminal fidelity (%)", title="C. Fixed actions with weaker measurement")
ax.text(.03, .07, "Archived actions and noise; open-loop replay", transform=ax.transAxes, fontsize=8)

ax = axes[1, 1]
colors = {"single_shot": "#bb6633", "expected_energy": "#338866"}
positions = {"single_shot": 0, "expected_energy": 1}
for arm in continuation["arms"].values():
    offset = -.09 if arm["seed"] == 20261104 else .09
    ax.errorbar(positions[arm["mode"]] + offset, 100 * arm["fidelity_mean"],
                yerr=100 * arm["fidelity_sd"] / np.sqrt(1000),
                fmt="o" if arm["seed"] == 20261104 else "s", capsize=3,
                color=colors[arm["mode"]])
ax.axhline(100 * continuation["start_fidelity_mean"], color="#3377aa", ls=":",
           label="Same starting policy (new evaluation seed)")
ax.axhline(50, color="#777777", ls="--", label="Initial-state score")
ax.set(xticks=[0, 1], xticklabels=["Single-shot reward", "Expected reward\n(diagnostic only)"],
       xlim=(-.5, 1.5), ylabel="Terminal fidelity (%)", title="D. Short continuations from the failed policy")
ax.ticklabel_format(axis="y", style="plain", useOffset=False)
ax.legend(fontsize=8, loc="upper left")
fig.suptitle("GHZ4 stagnation: saved 20,000-update run and bounded local diagnosis", fontsize=14)
fig.supxlabel("D: 200 updates per arm; final checkpoints; all 1,000 test episodes.\n"
               "Circles / squares: continuation seeds 20261104 / 20261105.\n"
               "Error bars: trajectory SE for each fixed policy, not uncertainty across full training runs.", fontsize=9)
for extension in ("png", "svg"):
    fig.savefig(root / f"stagnation.{extension}", dpi=180)
plt.close(fig)
