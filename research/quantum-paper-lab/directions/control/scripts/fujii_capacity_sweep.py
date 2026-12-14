"""Fig. 5 right: total capacity vs input interval for V=10 at five coupling strengths."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

from fujii_fig5_compare import coords
from fujii_reservoir_capacity import RCOND, SEED, direct_check, features, hamiltonian, targets, test_r2

TAUS = [2.**power for power in range(-3, 8)]
COLORS = {1.: "rgb(100%, 0%, 0%)", .5: "rgb(0.392151%, 100%, 0%)",
          .2: "rgb(0%, 0%, 100%)", .1: "rgb(100%, 0%, 100%)", .05: "rgb(0%, 100%, 100%)"}
DELAYS = {task: list(range(501)) for task in ("STM", "PC")}
# Require every point within three combined standard errors plus vector reading
# allowance; also bound RMSE to 5% of the labeled capacity span.
AXES = {
    "STM": ("matrix(0.686091, 0, 0, -0.686449, 377.932445, 164.777082)", 5., 7, 1.5, .02),
    "PC": ("matrix(0.697654, 0, 0, -0.697476, 375.434765, 280.919202)", .5, 9, .2, .01),
}
PDF = Path(__file__).resolve().parents[3] / "references/ai-quantum/fulltext/1602.08159.pdf"


def reference(pdf, coupling):
    with tempfile.TemporaryDirectory() as temp:
        svg = Path(temp) / "paper.svg"
        subprocess.run(["pdftocairo", "-f", "8", "-l", "8", "-svg", str(pdf), str(svg)], check=True)
        paths = list(ET.parse(svg).iter("{http://www.w3.org/2000/svg}path"))
    result = {}
    for task, (transform, step, tick_count, _, _) in AXES.items():
        panel = [p for p in paths if p.get("transform") == transform]
        ticks = np.array([coords(p.get("d"))[0, 1] for p in panel[:tick_count]])
        unit = (tick_count - 1) * step / (ticks[-1] - ticks[0])
        if max(abs((ticks - ticks[0]) * unit - np.arange(tick_count) * step)) > .02:
            raise ValueError(f"Unrecognized {task} capacity axis")
        # Last lower tick of each group is a labeled decade: 1, 10, 100.
        decades = [coords(p.get("d"))[-4, 0] for p in panel[tick_count:tick_count + 3]]
        curve, = [p for p in panel if p.get("stroke") == COLORS[coupling]]
        segments = curve.get("d").strip().split(" M ")
        points = coords(segments[3])
        x = points[:, 0]
        if (abs((decades[0]+decades[2])/2-decades[1]) > .05
                or max(abs((x-decades[0])/(decades[1]-decades[0])-np.log10(TAUS))) > .002):
            raise ValueError(f"Unrecognized {task} log time grid")
        means = (points[:, 1]-ticks[0])*unit
        sds = []
        for i, (_, y) in enumerate(points):
            bar = coords(segments[4 + 3*i])
            if bar.shape != (2, 2) or max(abs(bar[:, 0]-x[i])) > .001:
                raise ValueError(f"Unrecognized {task} error bar at {TAUS[i]}")
            sds.append(float(max(abs(bar[:, 1]-y))*unit))
        result[task] = (means, sds)
    return result


def simulate(coupling):
    trials = []
    for index in range(20):
        coupling_seed, input_seed = np.random.SeedSequence([SEED, index]).spawn(2)
        matrix, couplings = hamiltonian(np.random.default_rng(coupling_seed), False, coupling)
        bits = np.random.default_rng(input_seed).integers(2, size=5000, dtype=np.int64)
        output = targets(bits, DELAYS)
        rows = []
        for tau in TAUS:
            readings, trace_error = features(matrix, bits, 1000, False, tau, 10)
            r2, rank = test_r2(readings.reshape(4000, 50), output)
            row = {"tau": tau, "rank": rank, "trace_error": trace_error}
            if index == 0:
                row["full_density_max_abs_error"] = direct_check(matrix, False, tau, 10)
            for task, scores in zip(DELAYS, np.split(r2, 2)):
                adjusted = scores - scores[-1]
                row[task] = {"total": float(adjusted.sum()), "delay_zero": float(adjusted[0]),
                             "raw_delay_500": float(scores[-1])}
            rows.append(row)
        trials.append({"index": index, "couplings": couplings, "rows": rows})
        print(f"J/Δ={coupling:g}, reservoir {index+1}/20", flush=True)
    return trials


def compare(trials, paper, omit_zero=False):
    result = {}
    for task, (means, paper_sds) in paper.items():
        _, _, _, rmse_limit, reading_error = AXES[task]
        rows = []
        for j, tau in enumerate(TAUS):
            samples = [trial["rows"][j][task] for trial in trials]
            totals = np.array([s["total"] - (s["delay_zero"] if omit_zero else 0.) for s in samples])
            local = float(totals.mean())
            sd = float(totals.std(ddof=1))
            limit = 3 * np.hypot(paper_sds[j], sd)/np.sqrt(20) + reading_error
            delta = local - means[j]
            rows.append({"tau": tau, "paper": means[j], "paper_sd": paper_sds[j], "local": local,
                         "local_sd": sd, "delta": delta, "limit": limit, "within_limit": bool(abs(delta) <= limit)})
        rmse = float(np.sqrt(np.mean([r["delta"]**2 for r in rows])))
        result[task] = {"rmse": rmse, "rmse_limit": rmse_limit, "reading_allowance": reading_error,
                        "passed": bool(rmse <= rmse_limit and all(r["within_limit"] for r in rows)), "points": rows}
    return result


def plot(result, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, len(result), figsize=(14, 5.8), sharex=True, sharey="row",
                             layout="constrained")
    for col, (coupling, curves) in enumerate(result.items()):
        for ax, (task, curve) in zip(axes[:, col], curves.items()):
            rows = curve["points"]
            for source, label, style in (("paper", "Paper", "s--"), ("local", "Simulation", "o-")):
                ax.errorbar(TAUS, [r[source] for r in rows], [r[source+"_sd"] for r in rows],
                            fmt=style, markersize=3, lw=1.1, elinewidth=.6, label=label)
            ax.set_xscale("log", base=2)
            ax.set_xticks([.125, .5, 2, 8, 32, 128], ["⅛", "½", "2", "8", "32", "128"])
            if col == 0:
                ax.set_ylabel(f"{task} capacity")
        axes[0, col].set_title(f"J/Δ = {coupling}")
    axes[0, -1].legend()
    fig.supxlabel("Input interval τΔ")
    fig.suptitle("Fujii & Nakajima, Fig. 5 right   |   V = 10   |   Error bars: SD")
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Output metrics JSON")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result, sensitivity, all_trials = {}, {}, {}
    for coupling in COLORS:
        paper = reference(PDF, coupling)
        trials = simulate(coupling)
        key = f"{coupling:g}"
        all_trials[key] = trials
        result[key] = compare(trials, paper)
        sensitivity[key] = compare(trials, {"PC": paper["PC"]}, omit_zero=True)["PC"]
    details = {"base_seed": SEED, "rcond": RCOND, "sample_times": "v*tau/10, v=1..10",
               "coupling_sum": "i < j", "washout_train_test": [1000, 3000, 1000],
               "capacity": "sum over d=0..500 of r2(d)-r2(500)", "trials_by_coupling": all_trials}
    (args.output.parent/"trials.json").write_text(json.dumps(details, indent=2, allow_nan=False)+"\n")
    args.output.write_text(json.dumps({"source": "arXiv:1602.08159v2 Fig. 5 right",
        "rule": "all abs(delta) <= 3*hypot(paper_sd, local_sd)/sqrt(20)+reading_allowance and RMSE <= rmse_limit",
        "results": result, "paired_PC_omitting_delay_zero_diagnostic": sensitivity},
        indent=2, allow_nan=False)+"\n")
    plot(result, args.output.parent/"comparison.png")
