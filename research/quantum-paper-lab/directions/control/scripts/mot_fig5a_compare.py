"""Compare local Fig. 5a deployment reward traces against the published curves.

Primary metric: the smoothed reward of rate r divided by the no-drift (rate 0)
trace at the same episode. The no-drift trace is the reference because both the
published curves and the local run keep improving after episode 30k, so a fixed
pre-deployment baseline misstates the plateau. The published curves were extracted
from the journal PDF (already smoothed by the authors, moving average size 32);
local raw per-episode rewards are smoothed the same way here. Same-sign pairing:
the author's negative rates and the local negative drift are both the direction
that is hard to compensate with the action slack (see protocol.md).
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

BASELINE_EPISODES = (28000, 30000)
WINDOW = 32
RATES = ("1.6", "0.82", "0.33", "0.0", "-0.33", "-0.82", "-1.6")
SLOW = ("0.33", "0.0", "-0.33")
FAST = ("0.82", "1.6", "-0.82", "-1.6")


def smooth(values, window=WINDOW):
    kernel = np.ones(window)
    summed = np.convolve(values, kernel, mode="same")
    counts = np.convolve(np.ones_like(values), kernel, mode="same")
    return summed / counts


def load_paper(path):
    traces = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            traces.setdefault(row["rate_Gamma_per_10000"], {})[int(row["episode"])] = float(
                row["paper_reward_fraction_of_visible_height"])
    return traces


def load_local(deploy_dir):
    rewards = {}
    with (deploy_dir / "deployment.jsonl").open() as f:
        for line in f:
            row = json.loads(line)
            rewards[row["episode"]] = row["reward"]
    episodes = np.array(sorted(rewards))
    values = np.array([rewards[int(ep)] for ep in episodes])
    return episodes, smooth(values), len(rewards)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True,
                        help="directory containing mot-fig5a deployment dirs")
    parser.add_argument("--dir-prefix", default="mot-fig5a-r",
                        help="deployment directory prefix (mot-fig5a-r or mot-fig5a-rep-r)")
    parser.add_argument("--reference-dir", type=Path, default=None,
                        help="no-drift deployment dir; defaults to the rate-0 dir of this batch")
    parser.add_argument("--init-training", type=Path, default=None,
                        help="initial-phase training.jsonl; rewards of episodes 28k-30k give the baseline")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    paper = load_paper(args.paper)
    grid = np.array(sorted(next(iter(paper.values()))))
    deploy_mask = grid > BASELINE_EPISODES[1]
    baseline_mask = (grid >= BASELINE_EPISODES[0]) & (grid <= BASELINE_EPISODES[1])

    paper_zero = np.array([paper["0.0"][int(ep)] for ep in grid])
    paper_zero_norm = paper_zero / np.mean(paper_zero[baseline_mask])
    local_smoothed = {}
    available = []
    for rate in RATES:
        dir_rate = "0" if rate == "0.0" else rate
        deploy = args.results / f"{args.dir_prefix}{dir_rate}-20261224"
        if not (deploy / "deployment.jsonl").exists():
            continue
        episodes, smoothed, n_rows = load_local(deploy)
        if n_rows < 100000:
            continue  # incomplete run
        available.append(rate)
        local_smoothed[rate] = np.interp(grid, episodes, smoothed)
    if args.reference_dir is None and "0.0" not in available:
        raise ValueError("the no-drift rate 0 run is required as the reference (or pass --reference-dir)")
    if args.reference_dir is not None:
        ref_episodes, ref_smoothed, ref_rows = load_local(args.reference_dir)
        if ref_rows < 100000:
            raise ValueError("reference run is incomplete")
        local_zero = np.interp(grid, ref_episodes, ref_smoothed)  # raw, un-normalized
        reference_label = str(args.reference_dir)
    else:
        local_zero = local_smoothed["0.0"]
        reference_label = "in-batch rate 0"

    rows = []
    summary = {}
    for rate in available:
        paper_trace = np.array([paper[rate][int(ep)] for ep in grid])
        # An explicit --reference-dir always wins; otherwise use the in-batch rate 0.
        denom = local_zero if args.reference_dir is not None else local_smoothed["0.0"]
        if rate == "0.0" and "0.0" not in local_smoothed:
            continue  # no in-batch no-drift run; reference comes from --reference-dir
        with np.errstate(divide="ignore", invalid="ignore"):
            local_rel = local_smoothed[rate] / denom
        if rate == "0.0":
            local_rel[~np.isfinite(local_rel)] = 1.0  # self-reference by definition
        paper_rel = paper_trace / paper_zero
        finite = np.isfinite(local_rel[deploy_mask])
        local_min = float(np.min(local_rel[deploy_mask][finite]))
        paper_min = float(np.min(paper_rel[deploy_mask]))
        local_end, paper_end = float(local_rel[-1]), float(paper_rel[-1])
        if args.init_training is not None:
            base_rewards = {}
            with args.init_training.open() as f:
                for line in f:
                    row = json.loads(line)
                    if BASELINE_EPISODES[0] <= row["completed_episode"] <= BASELINE_EPISODES[1]:
                        base_rewards[row["completed_episode"]] = row["reward"]
            local_base = float(np.mean([base_rewards[ep] for ep in sorted(base_rewards)]))
        else:
            local_base = float(np.mean(local_smoothed[rate][baseline_mask]))
        with np.errstate(divide="ignore", invalid="ignore"):
            local_base_ret_series = local_smoothed[rate] / local_base
        local_baseline_ret = float(np.min(local_base_ret_series[deploy_mask][np.isfinite(local_base_ret_series[deploy_mask])]))
        paper_baseline_ret = float(np.min((paper_trace / np.mean(paper_trace[baseline_mask]))[deploy_mask]))
        summary[rate] = {"local_baseline_reward": local_base if args.init_training is not None else None,
                         "local_min_vs_nodrift": local_min, "paper_min_vs_nodrift": paper_min,
                         "local_end_vs_nodrift": local_end, "paper_end_vs_nodrift": paper_end,
                         "min_diff": local_min - paper_min, "end_diff": local_end - paper_end,
                         "local_min_vs_baseline": local_baseline_ret, "paper_min_vs_baseline": paper_baseline_ret}
        for ep, loc, pap in zip(grid, local_rel, paper_rel):
            if ep <= BASELINE_EPISODES[1]:
                continue  # pre-deployment grid points: paper rewards are near zero and ratios are meaningless
            def cell(value):
                return "" if not np.isfinite(value) else round(float(value), 6)
            rows.append({"rate": rate, "episode": int(ep),
                         "local_vs_nodrift": cell(loc), "paper_vs_nodrift": cell(pap),
                         "diff": cell(loc - pap) if np.isfinite(loc) and np.isfinite(pap) else ""})
    with (args.output / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    metrics = {"smoothing_window": WINDOW, "baseline_episodes": list(BASELINE_EPISODES),
               "reference": reference_label,
               "primary_metric": "smoothed reward of rate r divided by the no-drift trace at the same episode",
               "rates": summary}
    metrics["slow_min_local"] = min((summary[r]["local_min_vs_nodrift"] for r in SLOW if r in summary), default=None)
    metrics["slow_min_paper"] = min((summary[r]["paper_min_vs_nodrift"] for r in SLOW if r in summary), default=None)
    metrics["fast_min_local"] = min(summary[r]["local_min_vs_nodrift"] for r in FAST if r in summary)
    metrics["fast_min_paper"] = min(summary[r]["paper_min_vs_nodrift"] for r in FAST if r in summary)
    metrics["asymmetry_local"] = summary["-1.6"]["local_min_vs_nodrift"] - summary["1.6"]["local_min_vs_nodrift"]
    metrics["asymmetry_paper"] = summary["-1.6"]["paper_min_vs_nodrift"] - summary["1.6"]["paper_min_vs_nodrift"]
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps({k: metrics[k] for k in ("slow_min_local", "slow_min_paper", "fast_min_local",
                                              "fast_min_paper", "asymmetry_local", "asymmetry_paper")},
                     indent=2))
    for rate in available:
        s = summary[rate]
        print(f"rate {rate:>5}: min local {s['local_min_vs_nodrift']:.3f} paper {s['paper_min_vs_nodrift']:.3f} | "
              f"end local {s['local_end_vs_nodrift']:.3f} paper {s['paper_end_vs_nodrift']:.3f}")


if __name__ == "__main__":
    main()
