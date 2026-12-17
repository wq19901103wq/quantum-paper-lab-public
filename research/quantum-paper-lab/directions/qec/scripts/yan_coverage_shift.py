"""Invert a shared seen/novel mixture for Yan Fig. 3a Large MLP."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results"
SOURCE = BASE / "yan-coverage-20261217"
SEEDS = (17, 29, 43)
PAPER = {
    3: {
        "mean": 1.6766662082492614,
        "mwpm": 1.6599997417936598,
        "min": 1.6620004903756393,
        "max": 1.703985186770021,
        "mean_tol": 0.2467733845817258,
        "mwpm_tol": 0.24554870973458348,
    },
    5: {
        "mean": 7.516685788461051,
        "mwpm": 1.3699976718215132,
        "min": 7.251970105877471,
        "max": 7.804150525227096,
        "mean_tol": 0.58320454624932,
        "mwpm_tol": 0.23567184880366432,
    },
}


def linear_band(a, b, low, high):
    """Return p in [0,1] where a+p*(b-a) lies in [low,high]."""
    if a == b:
        return (0.0, 1.0) if low <= a <= high else None
    x, y = (low - a) / (b - a), (high - a) / (b - a)
    lo, hi = max(0.0, min(x, y)), min(1.0, max(x, y))
    return (lo, hi) if lo <= hi else None


def intersect(bands):
    if not bands or None in bands:
        return None
    lo, hi = max(b[0] for b in bands), min(b[1] for b in bands)
    return (lo, hi) if lo <= hi else None


def rate(group, field, seed=None):
    errors = group[field]
    count = (
        errors[SEEDS.index(seed)]
        if seed is not None
        else sum(errors) / len(errors)
        if isinstance(errors, list)
        else errors
    )
    return count / group["n"] * 100


def derive(d, counts):
    paper = PAPER[d]
    sel, test = counts["selection"], counts["final"]
    n = sum(g["n"] for g in sel.values())
    measured = sel["seen"]["n"] / n
    bands = []
    bands.append(
        linear_band(
            rate(sel["novel"], "errors"),
            rate(sel["seen"], "errors"),
            paper["mean"] - paper["mean_tol"],
            paper["mean"] + paper["mean_tol"],
        )
    )
    bands.append(
        linear_band(
            rate(sel["novel"], "mwpm"),
            rate(sel["seen"], "mwpm"),
            paper["mwpm"] - paper["mwpm_tol"],
            paper["mwpm"] + paper["mwpm_tol"],
        )
    )
    seed_bands = []
    for seed in SEEDS:
        novel = rate(sel["novel"], "errors", seed)
        seen = rate(sel["seen"], "errors", seed)
        seed_bands.append(linear_band(novel, seen, paper["min"], paper["max"]))
    common = intersect(bands + seed_bands)
    allowed = None
    if common:
        allowed = [math.ceil(common[0] * n - 1e-10), math.floor(common[1] * n + 1e-10)]
        if allowed[0] > allowed[1]:
            allowed = None
    observed = sel["seen"]["n"]
    shift = (
        None
        if allowed is None
        else max(allowed[0], min(observed, allowed[1])) - observed
    )
    proj = {}
    if common:
        ta = rate(test["novel"], "errors")
        tb = rate(test["seen"], "errors")
        proj["mlp_mean_pct"] = [ta + p * (tb - ta) for p in common]
        ma = rate(test["novel"], "mwpm")
        mb = rate(test["seen"], "mwpm")
        proj["mwpm_pct"] = [ma + p * (mb - ma) for p in common]
    return {
        "distance": d,
        "observed_seen_count": sel["seen"]["n"],
        "selection_n": n,
        "observed_seen_fraction": measured,
        "mean_band_p": bands[0],
        "mwpm_band_p": bands[1],
        "per_seed_range_bands_p": seed_bands,
        "common_feasible_p": common,
        "feasible_seen_count_integer": allowed,
        "nearest_sample_count_change": shift,
        "independent_test_projection_pct": proj,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    counts = json.loads((SOURCE / "counts.json").read_text())
    out = {
        "protocol": "results/yan-coverage-shift-20261218/protocol.md",
        "interpretation": "post-hoc fixed-within-group mixture inversion; no retraining or reselection",
        "distances": {str(d): derive(d, counts[str(d)]) for d in (3, 5)},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    fields = [
        "distance",
        "observed_seen_count",
        "selection_n",
        "observed_seen_fraction",
        "mean_band_p",
        "mwpm_band_p",
        "per_seed_range_bands_p",
        "common_feasible_p",
        "feasible_seen_count_integer",
        "nearest_sample_count_change",
        "independent_test_projection_pct",
    ]
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for row in out["distances"].values():
            w.writerow(
                {
                    k: json.dumps(v) if isinstance(v, (dict, tuple, list)) else v
                    for k, v in row.items()
                }
            )


if __name__ == "__main__":
    main()
