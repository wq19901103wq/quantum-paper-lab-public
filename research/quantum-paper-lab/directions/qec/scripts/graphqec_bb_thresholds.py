#!/usr/bin/env python3
"""Recompute published BB thresholds and scan common contiguous p windows."""

import argparse
import csv
import json
import math
from pathlib import Path

PAPER = {"BPOSD": 0.007582, "GraphQEC": 0.007619}
TOL = 0.0000005
INPUT = Path("results/graphqec-d5-20261216/threshold-inputs.csv")
LOW = Path("results/graphqec-bb-thresholds-20261218/low-counts.csv")
FIELDS = [
    "mode",
    "p_min",
    "p_max",
    "bposd_threshold",
    "bposd_delta",
    "graphqec_threshold",
    "graphqec_delta",
    "worst_abs_delta",
    "joint_hit",
    "bposd_72_points",
    "bposd_144_points",
    "graphqec_72_points",
    "graphqec_144_points",
]


def fit(points):
    xs = [math.log(p) for p, _ in points]
    ys = [math.log(y) for _, y in points]
    xm, ym = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / sum(
        (x - xm) ** 2 for x in xs
    )
    return ym - slope * xm, slope


def threshold(low, high):
    a, b = fit(low)
    c, d = fit(high)
    if abs(b - d) < 1e-14:
        raise ValueError("parallel fitted lines have no finite intersection")
    return math.exp((c - a) / (b - d))


def load(path, low_path=LOW):
    groups = {(m, n): [] for m in PAPER for n in (72, 144)}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            if not row["series"].startswith("BBCode/"):
                continue
            method = row["series"].split("/", 1)[1]
            n, k, rounds = int(row["n"]), int(row["k"]), int(row["rounds"])
            p = float(row["p"])
            q = int(row["errors"]) / (k * int(row["shots"]))
            y = (1 - (1 - 2 * q) ** (1 / rounds)) / 2
            groups[(method, n)].append((p, y))
    with low_path.open(newline="") as f:
        low = list(csv.DictReader(f))
    if [int(r["line"]) for r in low] != [233, 234, 235]:
        raise ValueError("expected three first-release records")
    points = groups["GraphQEC", 144]
    for r in low:
        p = float(r["p"])
        if (
            r["series"] != "BBCode/GraphQEC"
            or r["n"] != "144"
            or p > 0.002
            or p in dict(points)
        ):
            raise ValueError("unexpected or duplicate low-p record")
        q = int(r["errors"]) / (int(r["k"]) * int(r["shots"]))
        points.append((p, -math.expm1(math.log1p(-2 * q) / int(r["rounds"])) / 2))
    points.sort()
    return groups


def record(mode, lo, hi, groups):
    selected = {}
    for method in PAPER:
        for n in (72, 144):
            pts = [
                (p, y)
                for p, y in groups[(method, n)]
                if lo <= p <= hi
                and p <= 0.0075
                and y > 0
                and not (
                    mode == "published_exclusion"
                    and method == "GraphQEC"
                    and n == 144
                    and p <= 0.002
                )
            ]
            if len(pts) < 3:
                return None
            selected[(method, n)] = pts
    vals = {m: threshold(selected[(m, 72)], selected[(m, 144)]) for m in PAPER}
    db, dg = vals["BPOSD"] - PAPER["BPOSD"], vals["GraphQEC"] - PAPER["GraphQEC"]
    return {
        "mode": mode,
        "p_min": lo,
        "p_max": hi,
        "bposd_threshold": vals["BPOSD"],
        "bposd_delta": db,
        "graphqec_threshold": vals["GraphQEC"],
        "graphqec_delta": dg,
        "worst_abs_delta": max(abs(db), abs(dg)),
        "joint_hit": abs(db) <= TOL and abs(dg) <= TOL,
        "bposd_72_points": len(selected[("BPOSD", 72)]),
        "bposd_144_points": len(selected[("BPOSD", 144)]),
        "graphqec_72_points": len(selected[("GraphQEC", 72)]),
        "graphqec_144_points": len(selected[("GraphQEC", 144)]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=INPUT)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    groups = load(args.input)
    published = {}
    for method in PAPER:
        pts = {
            n: [
                (p, y)
                for p, y in groups[(method, n)]
                if p <= 0.0075
                and not (method == "GraphQEC" and n == 144 and p <= 0.002)
            ]
            for n in (72, 144)
        }
        value = threshold(pts[72], pts[144])
        published[method] = {
            "paper": PAPER[method],
            "local": value,
            "delta": value - PAPER[method],
            "points_72": len(pts[72]),
            "points_144": len(pts[144]),
            "within_tolerance": abs(value - PAPER[method]) <= TOL,
        }
    grid = sorted({p for entries in groups.values() for p, _ in entries if p <= 0.0075})
    available_low = [(p, y) for p, y in groups[("GraphQEC", 144)] if p <= 0.002]
    windows = []
    for mode in ("published_exclusion", "include_low_network_144"):
        found = []
        for i, lo in enumerate(grid):
            for hi in grid[i + 1 :]:
                item = record(mode, lo, hi, groups)
                if item:
                    found.append(item)
        hits = [x for x in found if x["joint_hit"]]
        nearest = min(
            found,
            key=lambda x: (
                x["worst_abs_delta"],
                -sum(x[k] for k in FIELDS[-4:]),
                x["p_min"],
                x["p_max"],
            ),
        )
        windows.extend(found)
        if mode == "published_exclusion":
            original_window = {
                "valid_windows": len(found),
                "joint_hit_windows": len(hits),
                "nearest": nearest,
            }
        else:
            inclusive_window = {
                "valid_windows": len(found),
                "joint_hit_windows": len(hits),
                "nearest": nearest,
                "low_network_points_available": len(available_low),
                "omitted_zero_error_points": [p for p, y in available_low if y == 0],
                "positive_low_points": sum(y > 0 for p, y in available_low),
                "full_window": record(mode, grid[0], grid[-1], groups),
            }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "input": str(args.input),
                "low_counts": str(LOW),
                "paper_targets": PAPER,
                "tolerance": TOL,
                "published_selection": published,
                "window_scan": {
                    "published_exclusion": original_window,
                    "include_low_network_144": inclusive_window,
                },
            },
            indent=2,
        )
        + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(windows)


if __name__ == "__main__":
    main()
