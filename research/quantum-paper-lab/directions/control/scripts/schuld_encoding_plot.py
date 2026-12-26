"""Draw every preselected trajectory and the separate terminal-error distributions."""
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


def plot(out, curves, seeds, panels):
    colors = ["#b24021", "#00746d"]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.3))
    fig.subplots_adjust(left=.085, right=.97, top=.82, bottom=.11, wspace=.23, hspace=.47)
    fig.text(.085, .93, "Five encodings of the same input", fontsize=18, weight="bold")
    fig.text(.085, .878, "Figure 4   /   70 inputs    •    Adam, 200 steps    •    fixed terminal weights", color="#445564")
    for col, (tag, title, ink) in enumerate(zip(("S5", "P5"), ("Serial", "Parallel"), colors)):
        ax = axes[0, col]
        data = curves[(curves["arm"] == "main") & (curves["panel"] == tag)]
        x = data["x"][:70]
        ax.plot(x, data["prediction"].reshape(5, 70).T, color=ink, lw=1.45, alpha=.65)
        ax.scatter(x, data["target"][:70], color="white", edgecolor="#172836", s=11, lw=.75, zorder=4)
        ax.set(ylim=(-.66, .8), xticks=[-6,-3,0,3,6], ylabel="Z expectation" if not col else "")
        ax.set_title(f"{title}   /   {panels[tag]['hits']} of 5 within tolerance", loc="left",
                     color=ink, fontsize=12, weight="bold")
        ax = axes[1, col]
        for arm, color in (("main", ink), ("modern", "#7b8699")):
            errors = np.sort(seeds["rmse200"][(seeds["arm"] == arm) & (seeds["panel"] == tag)])
            ax.step(np.r_[0, errors, max(.35, errors[-1])], np.r_[0, np.arange(1,101),100],
                    where="post", color=color, lw=2)
        ax.axvline(.05, color="#26394a", ls="--", lw=1.15)
        ax.set(xlim=(0, max(.35, seeds["rmse200"].max() * 1.02)), ylim=(0,104), xlabel="Terminal RMSE",
               ylabel="Runs at or below RMSE" if not col else "")
        ax.set_title("100 new seeds   /   cumulative count", loc="left", fontsize=11, color="#233344")
        ax.legend([Line2D([], [], color=ink, lw=2), Line2D([], [], color="#7b8699", lw=2),
                   Line2D([], [], color="#26394a", ls="--")],
                  ["2020 moments", "Zero moments", "0.05"], loc="lower right", frameon=False, fontsize=8)
    for ax in axes.flat:
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#adbac8")
        ax.grid(axis="y", color="#e3e9ed", lw=.8)
        ax.tick_params(length=0, labelsize=9, pad=5)
        ax.set_axisbelow(True)
    fig.savefig(out / "encoding.png", dpi=165)
    plt.close(fig)
