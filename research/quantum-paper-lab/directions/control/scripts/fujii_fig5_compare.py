"""Read Fig. 5 left from the v2 PDF, then compare with independently simulated trials."""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

COLORS = {"rgb(0%, 0%, 0%)": "LR", "rgb(100%, 0%, 0%)": "V1",
          "rgb(0.392151%, 100%, 0%)": "V2", "rgb(0%, 0%, 100%)": "V5",
          "rgb(78.039551%, 78.039551%, 0%)": "V10", "rgb(0%, 100%, 100%)": "V25",
          "rgb(100%, 0%, 100%)": "V50"}
PANELS = {"STM": ("matrix(0.753929, 0, 0, -0.75413, 99.857405, 164.777082)", range(51)),
          "PC": ("matrix(0.756242, 0, 0, -0.75413, 101.522525, 279.670362)", range(1, 11))}


def coords(segment):
    return np.array([float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", segment)]).reshape(-1, 2)


def reference(svg, task):
    transform, delays = PANELS[task]
    paths = [p for p in svg.iter("{http://www.w3.org/2000/svg}path") if p.get("transform") == transform]
    tick_y = np.array([coords(p.get("d"))[0, 1] for p in paths[:6]])
    y0, y1 = tick_y[[0, -1]]
    x0, x1 = coords(paths[0].get("d"))[[0, 2], 0]
    if np.max(np.abs((tick_y-y0)/(y1-y0) - np.linspace(0, 1, 6))) > 0.0005:
        raise ValueError("Unrecognized y axis")
    grid = np.arange(len(delays))
    curves = {}
    errors = {}
    for path in paths:
        segments = path.get("d").strip().split(" M ")
        if len(segments) < 10:
            continue
        label = COLORS[path.get("stroke")]
        if label not in curves:
            points = coords(segments[3])
            x = (points[:, 0] - x0) * grid[-1] / (x1-x0)
            if (np.max(abs(x-x.round())) > .02 or x[0] != 0 or abs(x[-1]-grid[-1]) > .02
                    or np.any(np.diff(x) <= 0)):
                raise ValueError(f"Unrecognized delay curve {task} {label}")
            curves[label] = (np.interp(grid, x.round(), points[:, 1])-y0)/(y1-y0)
            errors[label] = np.full(len(delays), np.nan)
            segments = segments[4:]
        for s in segments:
            points = coords(s)
            if len(points) != 2 or points[0, 0] != points[1, 0]:
                continue
            x = (points[0, 0]-x0) * grid[-1] / (x1-x0)
            k = round(x)
            if abs(k-x) < .02 and 0 <= k < len(grid):
                ends = (points[:, 1] - y0)/(y1-y0)
                errors[label][k] = np.max(np.abs(ends-curves[label][k]))
    if set(curves) != set(COLORS.values()):
        raise ValueError("Missing curves")
    for label, sd in errors.items():
        missing = np.flatnonzero(np.isnan(sd)).tolist()
        if task == "STM" and missing == [0] and abs(curves[label][0]-1) < .0005:
            sd[0] = 0.0  # No resolvable error bar at the upper endpoint.
        elif missing:
            raise ValueError(f"Missing error bar {task} {label} {missing}")
    return curves, errors


def compare(pdf, trials_file):
    trials = json.loads(trials_file.read_text())
    if len(trials["trials"]) != 20:
        raise ValueError("Comparison requires all 20 trials")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "page8.svg"
        subprocess.run(["pdftocairo", "-f", "8", "-l", "8", "-svg", str(pdf), str(path)], check=True)
        page = ET.parse(path)
    results = {}
    for task, (_, delays) in PANELS.items():
        if list(delays) != trials["delays"][task]:
            raise ValueError("Different simulation and paper delay grids")
        curves, errors = reference(page, task)
        results[task] = {}
        for label, paper in curves.items():
            samples = np.array([t["scores"][label][task] for t in trials["trials"]])
            mean, sd = samples.mean(axis=0), samples.std(axis=0, ddof=1)
            delta = mean-paper
            limit = 3*np.sqrt((errors[label]**2 + sd**2)/20) + 0.01
            passed = np.abs(delta) <= limit
            rmse = float(np.sqrt(np.mean(delta**2)))
            cols = np.stack([paper, errors[label], mean, sd, delta, limit], axis=1)
            rows = [{"delay": d, **dict(zip(("paper", "paper_sd", "local", "local_sd", "delta", "limit"), values)),
                     "within_limit": bool(ok)} for d, values, ok in zip(delays, cols, passed)]
            results[task][label] = {"rmse": rmse, "within_limit": int(passed.sum()),
                                    "passed": bool(passed.all() and rmse <= .05), "points": rows}
    return {"source": "arXiv:1602.08159v2 p.8, Fig. 5 left. Vector line and untruncated half of SD bar.",
            "trials": 20, "rule": "RMSE <= 0.05 and all abs(delta) <= 3*sqrt((paper_sd^2+local_sd^2)/20)+0.01",
            "results": results}


def plot(result, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = ["#242424", "#ae3329", "#37854a", "#235bac", "#967016", "#078089", "#ae4497"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex="col", sharey="row",
                             height_ratios=[2, 1], layout="constrained")
    for column, (task, curves) in enumerate(result["results"].items()):
        main, diff = axes[:, column]
        for (label, curve), color in zip(curves.items(), colors):
            rows = curve["points"]
            x = [r["delay"] for r in rows]
            main.plot(x, [r["paper"] for r in rows], color=color, ls="--", lw=1.4)
            main.plot(x, [r["local"] for r in rows], color=color, lw=1.3, label=label)
            diff.plot(x, [r["delta"] for r in rows], color=color, lw=1.4)
        main.set_title({"STM": "(a) Short-term memory", "PC": "(b) Parity check"}[task])
        main.set_ylim(-.035, 1.04)
        diff.axhline(0, color="#666666", lw=.7)
        diff.set_xlabel("Delay (input steps)")
    axes[0, 0].set_ylabel("Delay capacity")
    axes[1, 0].set_ylabel("Simulation − paper")
    axes[0, 0].legend(ncol=2, fontsize=8)
    fig.suptitle("Fujii & Nakajima, Fig. 5 left      Dashed: paper   /   Solid: independent simulation", fontsize=12)
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("trials", type=Path)
    args = parser.parse_args()
    result = compare(args.pdf, args.trials)
    folder = args.trials.parent
    (folder/"metrics.json").write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    plot(result, folder/"comparison.png")
