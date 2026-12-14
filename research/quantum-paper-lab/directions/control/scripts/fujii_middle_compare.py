"""Compare 20 simulated reservoirs against the archived Fig. 5 middle readings."""
import argparse
import json
from pathlib import Path

import numpy as np

from fujii_middle import N, TAUS, VIRTUAL_NODES, simulate

LIMITS = {"STM": (1.10, .10), "PC": (.35, .04)}


def compare(trials, paper):
    if (len(trials) != N or [r["index"] for r in trials] != list(range(N)) or
            any([r["tau"] for r in t["rows"]] != TAUS for t in trials) or
            paper["tau"] != TAUS or paper["V"] != list(VIRTUAL_NODES)):
        raise ValueError("Require 20 unique reservoirs on the complete paper grid")
    result = {"source": paper["source"], "trials": N,
              "rule": "all abs(delta) <= 3*local_sd/sqrt(20)+allowance and RMSE <= rmse_limit",
              "caption": "tau >= 0.5", "results": {}}
    for task, (rmse_limit, allowance) in LIMITS.items():
        curves = {}
        for v, ref in zip(VIRTUAL_NODES, paper[task]["paper"], strict=True):
            rows = [[r[f"V{v}"][task] for r in t["rows"]] for t in trials]
            totals = np.array([[s["total"] for s in row] for row in rows])
            local, sd = totals.mean(axis=0), totals.std(axis=0, ddof=1)
            delta = local - ref
            limit = 3 * sd / np.sqrt(N) + allowance
            within = np.abs(delta) <= limit
            curve = {"points": [{"tau": tau, "paper": ref[j], "local": local[j],
                                 "local_sd": sd[j], "delta": delta[j], "limit": limit[j],
                                 "within_limit": bool(within[j])} for j, tau in enumerate(TAUS)]}
            for name, start in (("full", 0), ("caption", 2)):
                rmse = float(np.sqrt(np.mean(delta[start:]**2)))
                curve[name] = {"rmse": rmse, "within_limit": int(within[start:].sum()),
                               "passed": bool(within[start:].all() and rmse <= rmse_limit)}
            if task == "PC":
                zero = np.array([[s["delay_zero"] for s in row] for row in rows])
                curve["omit_zero_diagnostic_rmse"] = float(np.sqrt(np.mean((delta-zero.mean(axis=0))**2)))
            curves[f"V{v}"] = curve
        result["results"][task] = {"rmse_limit": rmse_limit, "allowance": allowance, "curves": curves}
    return result


def plot(metrics, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(14, 6.2), layout="constrained")
    for row, (task, data) in enumerate(metrics["results"].items()):
        curves = data["curves"].values()
        for col, (key, title) in enumerate((("paper", "Paper"), ("local", "Simulation"),
                                            ("delta", "Simulation − paper"))):
            ax = axes[row, col]
            grid = np.array([[p[key] for p in c["points"]] for c in curves])
            if col == 2:
                lo, hi = (-5.5, 5.5) if task == "STM" else (-1.6, 1.6)
            else:
                lo, hi = (0, 25) if task == "STM" else (0, 7.5)
            im = ax.imshow(grid, origin="lower", aspect="auto", interpolation="nearest",
                           vmin=lo, vmax=hi, cmap="RdBu_r" if col == 2 else "viridis")
            ax.set_title(f"{task}  ·  {title}")
            ax.set_xticks(range(11), ["⅛", "¼", "½", *map(str, (1, 2, 4, 8, 16, 32, 64, 128))])
            ax.set_yticks(range(6), VIRTUAL_NODES)
            ax.axvline(1.5, ls=":", color="white" if col != 2 else "#444", lw=1)
            if col == 0:
                ax.set_ylabel("Virtual nodes V")
            if col:
                fig.colorbar(im, ax=ax, shrink=.90)
    fig.suptitle("Fujii & Nakajima, Fig. 5 middle   |   20 reservoirs   |   Caption range right of dotted line")
    fig.supxlabel("Input interval τΔ")
    fig.savefig(path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path, nargs="?", help="Reanalyse an existing trials.json")
    parser.add_argument("paper", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]
                        / "results/fujii-middle-20261214/paper.json")
    parser.add_argument("--output", type=Path, help="Run all 20 reservoirs and write metrics here")
    args = parser.parse_args()
    if (args.trials is None) == (args.output is None):
        parser.error("Choose --output for a fresh run or supply the saved trials")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.trials = args.output.with_name("trials.json")
        args.trials.write_text(json.dumps(simulate(), allow_nan=False, indent=2) + "\n")
    data = compare(json.loads(args.trials.read_text())["trials"], json.loads(args.paper.read_text()))
    dest = args.trials.parent
    (args.output or dest/"metrics.json").write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")
    plot(data, dest/"comparison.png")
