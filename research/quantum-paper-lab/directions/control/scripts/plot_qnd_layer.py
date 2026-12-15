"""Show the fixed-angle discrepancy and the separate EPS hypothesis."""
import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

dest = Path(sys.argv[1])
with (dest/"comparison.csv").open() as f:
    rows = list(csv.DictReader(f))

def data(model, field):
    return np.array([float(r[field]) for r in rows if r["model"] == model])

x = data("printed_none", "x")
y = data("printed_none", "paper")
anchor = [r["anchor"]=="True" for r in rows if r["model"]=="printed_none"]
fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(9, 6.1),
                                    gridspec_kw={"height_ratios":[2., 1.]})
fig.subplots_adjust(left=.113, right=.97, top=.872, bottom=.12, hspace=.1)
fig.suptitle("Kimble et al.  |  Fixed squeeze angle in Fig. 4", x=.112,
             y=.97, ha="left", fontsize=16, weight="bold")
fig.text(.113, .894, "117 EPS vertices. Only the printed model uses the published parameters and axes.",
         color="#414d62", fontsize=10)
bottom.axhspan(-3, 3, color="#d5eee5")
bottom.axhline(0, color="#869497", linewidth=.8)
for key, color, label, style in [
        ("printed_none", "#b3471e", "Eq. (52), s = 0.1", "-"),
        ("R1_none", "#6d65a1", "R = 1, original axes", "--"),
        ("R1_y", "#007568", "R = 1, adjusted vertical scale", "-")]:
    pred = data(key, "calculated")
    top.loglog(x, pred, style, color=color, linewidth=2, label=label)
    bottom.semilogx(x, 100*(pred/y-1), style, color=color, linewidth=1.8)
top.scatter(x,y,s=11,facecolors="white",edgecolors="#1e3042",linewidth=.7,zorder=3,label="EPS")
top.scatter(x[anchor],y[anchor],marker="D",s=31,color="#1e3042",zorder=4,label="5 calibration points")
top.legend(ncol=1, frameon=False, loc="upper center", fontsize=8.6)
top.set_ylabel("Noise amplitude (figure units)")
bottom.set_ylabel("Relative error (%)")
bottom.set_xlabel(r"Frequency  $\Omega/\gamma$")
bottom.set_ylim(-20,31)
bottom.set_xticks([.4,.6,1,1.5,2,3,5,7,10], ["0.4","0.6","1","1.5","2","3","5","7","10"])
for ax in (top,bottom):
    ax.grid(True, which="major",linewidth=.55,color="#d9dfe6")
    ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)
    ax.minorticks_off()
fig.savefig(dest/"comparison.png", dpi=150)
