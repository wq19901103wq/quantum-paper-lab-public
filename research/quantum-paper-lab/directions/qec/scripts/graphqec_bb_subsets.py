#!/usr/bin/env python3
"""Exhaust common arbitrary p-point deletions under the published BB selection."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

PAPER = {"BPOSD": 0.007582, "GraphQEC": 0.007619}
TOL = 0.0000005
INPUT = Path("results/graphqec-d5-20261216/threshold-inputs.csv")
GROUPS = [(m, n) for m in PAPER for n in (72, 144)]
CSV_FIELDS = [
    "deleted_count",
    "available_masks",
    "bposd_hits",
    "graphqec_hits",
    "joint_hits",
    "minimum_worst_abs_delta",
    "representative_mask",
    "bposd_threshold",
    "graphqec_threshold",
    "bposd_delta",
    "graphqec_delta",
    "points_per_curve",
]


def fit(points):
    xs, ys = [math.log(p) for p, _ in points], [math.log(y) for _, y in points]
    xm, ym = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / sum(
        (x - xm) ** 2 for x in xs
    )
    return ym - slope * xm, slope


def threshold(low, high):
    a, b = fit(low)
    c, d = fit(high)
    if abs(b - d) < 1e-14:
        raise ValueError("parallel fitted lines")
    return math.exp((c - a) / (b - d))


def load(path=INPUT):
    groups = {key: [] for key in GROUPS}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            if not row["series"].startswith("BBCode/"):
                continue
            method = row["series"].split("/", 1)[1]
            n, k, rounds = int(row["n"]), int(row["k"]), int(row["rounds"])
            p = float(row["p"])
            q = int(row["errors"]) / (k * int(row["shots"]))
            y = -math.expm1(math.log1p(-2 * q) / rounds) / 2
            # Fixed publication rule, before applying any common deletion mask.
            if (
                p <= 0.0075
                and y > 0
                and not (method == "GraphQEC" and n == 144 and p <= 0.002)
            ):
                groups[(method, n)].append((p, y))
    ps = sorted(set(p for values in groups.values() for p, _ in values))
    if len(ps) != 14 or any(len(groups[key]) < 3 for key in GROUPS):
        raise ValueError(
            "expected a 14-point p grid and at least 3 selected points per curve"
        )
    return groups, ps


def evaluate(groups, ps, keep):
    chosen = {key: [(p, y) for p, y in groups[key] if p in keep] for key in GROUPS}
    if any(len(chosen[key]) < 3 for key in GROUPS):
        return None
    vals = {m: threshold(chosen[(m, 72)], chosen[(m, 144)]) for m in PAPER}
    delta = {m: vals[m] - PAPER[m] for m in PAPER}
    return {
        "mask": ",".join(f"{p:g}" for p in ps if p not in keep),
        "thresholds": vals,
        "deltas": delta,
        "worst": max(map(abs, delta.values())),
        "hits": {m: abs(delta[m]) <= TOL for m in PAPER},
        "points_per_curve": [len(chosen[k]) for k in GROUPS],
    }


def scan(groups, ps):
    buckets = {d: [] for d in range(12)}
    singles = []
    for d in range(12):
        for deleted in itertools.combinations(ps, d):
            item = evaluate(groups, ps, set(ps) - set(deleted))
            if item is not None:
                buckets[d].append(item)
                if d == 1:
                    singles.append(item)
    summaries, representatives = [], []
    for d, items in buckets.items():
        if not items:
            continue
        nearest = min(items, key=lambda x: (x["worst"], x["mask"]))
        summaries.append(
            {
                "deleted_count": d,
                "available_masks": len(items),
                "bposd_hits": sum(x["hits"]["BPOSD"] for x in items),
                "graphqec_hits": sum(x["hits"]["GraphQEC"] for x in items),
                "joint_hits": sum(all(x["hits"].values()) for x in items),
                "minimum_worst_abs_delta": nearest["worst"],
                "representative_mask": nearest["mask"],
                "bposd_threshold": nearest["thresholds"]["BPOSD"],
                "graphqec_threshold": nearest["thresholds"]["GraphQEC"],
                "bposd_delta": nearest["deltas"]["BPOSD"],
                "graphqec_delta": nearest["deltas"]["GraphQEC"],
                "points_per_curve": nearest["points_per_curve"],
            }
        )
        representatives.append({"deleted_count": d, **nearest})
    return summaries, representatives, singles


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=INPUT)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    groups, ps = load(args.input)
    original = evaluate(groups, ps, set(ps))
    summaries, reps, singles = scan(groups, ps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "input": str(args.input),
                "published_targets": PAPER,
                "tolerance": TOL,
                "fit": "unweighted least squares in log(error) versus log(p); intersection of n=72 and n=144 lines",
                "published_selection": {
                    "p_max": 0.0075,
                    "exclude_graphqec_n144_p_le": 0.002,
                },
                "original_selection": original,
                "by_deleted_count": summaries,
                "representative_masks": reps,
                "single_deletion_results": singles,
            },
            indent=2,
        )
        + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summaries)


if __name__ == "__main__":
    main()
