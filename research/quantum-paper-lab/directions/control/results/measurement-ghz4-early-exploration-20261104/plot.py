"""Plot the completed early-exploration study without training or sampling."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "final-comparison"
assert json.loads((OUT / "run.json").read_text())["status"] == "passed"
study = json.loads((HERE / "study.json").read_text())
result = json.loads((OUT / "comparison.json").read_text())
normal = HERE.parents[1] / study["baseline"]
colors = {"normal":"#2879ac", "early_floor03":"#d65a31"}
labels = {"normal":"Normal training", "early_floor03":"Floor 0.3 from initialization"}
plt.rcParams.update({"font.size":10, "axes.spines.top":False,
                     "axes.spines.right":False, "svg.fonttype":"none"})
fig, axes = plt.subplots(2, 2, figsize=(13.6, 10), layout="constrained")
records = {}
for label, directory in (("normal",normal), ("early_floor03",HERE / "floor03")):
    rows = [json.loads(line) for line in (directory / "progress.jsonl").read_text().splitlines()]
    rows = {r["update"]:r for r in rows if r["update"] <= 20000}
    records[label] = [rows[k] for k in sorted(rows)]
    steps = np.asarray([r["update"] for r in records[label]])
    values = 100*np.asarray([r["fidelity"] for r in records[label]])
    width = 5 if label == "normal" else 500
    # Both curves cover about 500 updates, but the old log has sparse batches.
    axes[0,0].plot(np.convolve(steps, np.ones(width)/width, "valid"),
                   np.convolve(values, np.ones(width)/width, "valid"),
                   color=colors[label], label=labels[label])
axes[0,0].axhline(50, color=".4", lw=1, ls=":")
axes[0,0].set(title="A  Training-batch terminal fidelity (smoothed)",
               xlabel="Training update", ylabel="Fidelity (%)", xlim=(0,20000))
axes[0,0].legend(fontsize=9, loc="lower right")
axes[0,0].text(.03,.04,
    f"Early arm: {result['training']['early_above_half_count']:,} / 10,240,000 episodes above 50.0001%\n"
    f"Highest observed: {100*result['training']['early_fidelity_max']:.4f}% (not a selected policy)",
    transform=axes[0,0].transAxes, fontsize=8)

early = records["early_floor03"]
steps = np.asarray([r["update"] for r in early])
std = np.asarray([r["std_by_channel"][:4] for r in early])
axes[0,1].plot(steps, std.mean(1), color=colors["early_floor03"], label="Mean across four feedback channels")
axes[0,1].fill_between(steps, std.min(1), std.max(1), color=colors["early_floor03"], alpha=.2,
                       label="Channel range (each averaged over batch/time)")
axes[0,1].axhline(.3, color=".4", lw=1, ls=":", label="Preset floor: 0.3")
axes[0,1].set(title="B  Feedback exploration in the early-intervention arm",
               xlabel="Training update (log scale)", ylabel="Gaussian standard deviation",
               xscale="log", xlim=(1,20000), ylim=(0,1.05))
axes[0,1].legend(fontsize=8, loc="upper right")

x = np.arange(2)
rules = (("normal",-.18,"#2879ac","Original sampling"),
         ("floor03",.18,"#d65a31","Feedback std floor 0.3"))
for rule, offset, color, name in rules:
    primary = [result["policies"][label][rule]["per_seed"]["100042"] for label in labels]
    values = [100*r["fidelity_mean"] for r in primary]
    bars = axes[1,0].bar(x+offset, values, width=.33, color=color,
                          yerr=[100*r["fidelity_se"] for r in primary], capsize=3, label=name)
    axes[1,0].bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=8, fontsize=9)
    for seed, shift in (("200042",-.035),("300042",.035)):
        supplementary = [100*result["policies"][label][rule]["per_seed"][seed]["fidelity_mean"]
                         for label in labels]
        axes[1,0].plot(x+offset+shift, supplementary, "o", ms=4,
                       color="white", markeredgecolor="black", markeredgewidth=.7)
axes[1,0].axhline(50, color=".4", lw=1, ls=":")
axes[1,0].axhline(99.79, color="#7b4c99", lw=1, ls="--")
axes[1,0].text(.02,.90,"Paper: 99.79% (settings not fully aligned)",
                transform=axes[1,0].transAxes, color="#7b4c99", fontsize=9)
axes[1,0].set(title="C  Final weights under BOTH sampling rules",
               ylabel="Terminal fidelity (%)", ylim=(0,105), xticks=x,
               xticklabels=["Normal training", "Floor from initialization"])
axes[1,0].legend(fontsize=8, loc="upper left", bbox_to_anchor=(0,.85))

native = [result["policies"][label]["normal" if label == "normal" else "floor03"]["per_seed"]["100042"]
          for label in labels]
for key, name, marker, color in (("p0000_mean","P(0000)","o","#2879ac"),
        ("p1111_mean","P(1111)","s","#d65a31"),
        ("coherence_abs_mean","Mean |rho(0000,1111)|","^","#7b4c99")):
    axes[1,1].plot(x,[r[key] for r in native],marker,color=color,label=name,ms=7)
axes[1,1].axhline(.5,color=".4",lw=1,ls=":",label="Ideal GHZ: all three = 0.5")
axes[1,1].set(title="D  Terminal states under native sampling rules",
               ylabel="Mean probability / coherence (log scale)", yscale="log", ylim=(1e-12,2),
               xticks=x, xticklabels=["Normal training", "Floor from initialization"], xlim=(-.4,1.4))
axes[1,1].legend(fontsize=8,loc="lower left")
for ax in axes.flat:
    ax.grid(axis="y",alpha=.15)
fig.suptitle("GHZ4: prevent feedback exploration from shrinking below 0.3\n"
             "Exact Born measurement; original terminal reward; final update 20,000; paired training seed 42", fontsize=13)
fig.supxlabel("A: training batches, not independent tests; normal = 5 saved batches, early = 500 updates per smooth window.\n"
              "C/D: primary seed 100042 (1000 trajectories); circles in C: two supplemental seeds (1000 each).\n"
              "Error bars: trajectory SE only. One training seed; no claim across all exploration mechanisms.", fontsize=9)
for extension in ("png","svg"):
    fig.savefig(OUT / f"comparison.{extension}", dpi=170)
plt.close(fig)
