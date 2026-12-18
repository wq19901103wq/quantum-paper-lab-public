#!/usr/bin/env python3
"""Compare fixed BB threshold crossings under four prespecified fit weights."""

import argparse
import csv
import json
import math
from pathlib import Path

PAPER = {"BPOSD": 0.007582, "GraphQEC": 0.007619}
TOL = 0.0000005
INPUT = Path("results/graphqec-d5-20261216/threshold-inputs.csv")
METHODS = ("equal", "shots", "errors", "delta_inverse_variance")
FIELDS = [
    "weighting",
    "method",
    "threshold",
    "paper",
    "delta",
    "within_tolerance",
    "n72",
    "n144",
]


def s11(errors, shots, k, rounds):
    q = errors / (shots * k)
    return -math.expm1(math.log1p(-2 * q) / rounds) / 2


def load(path):
    groups = {(method, n): [] for method in PAPER for n in (72, 144)}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if not row["series"].startswith("BBCode/"):
                continue
            method = row["series"].split("/", 1)[1]
            n, k, rounds, shots = (
                int(row[key]) for key in ("n", "k", "rounds", "shots")
            )
            p, errors = float(row["p"]), int(row["errors"])
            if method not in PAPER or n not in (72, 144) or p > 0.0075 or errors <= 0:
                continue
            if method == "GraphQEC" and n == 144 and p <= 0.002:
                continue
            y = s11(errors, shots, k, rounds)
            # Delta method for log(y), assuming independent Bernoulli logical bits.
            q = errors / (shots * k)
            dy_dq = (1 - 2 * q) ** (1 / rounds - 1) / rounds
            variance_log_y = (dy_dq / y) ** 2 * q * (1 - q) / (shots * k)
            groups[(method, n)].append(
                {
                    "p": p,
                    "y": y,
                    "shots": shots,
                    "errors": errors,
                    "inverse_variance": 1 / variance_log_y,
                }
            )
    return groups


def fit(points, weighting):
    if weighting not in METHODS:
        raise ValueError("unknown weighting")
    if len(points) < 2:
        raise ValueError("at least two points are required")
    weights = [
        1
        if weighting == "equal"
        else point["shots"]
        if weighting == "shots"
        else point["errors"]
        if weighting == "errors"
        else point["inverse_variance"]
        for point in points
    ]
    xs, ys = (
        [math.log(point["p"]) for point in points],
        [math.log(point["y"]) for point in points],
    )
    total = sum(weights)
    xm = sum(w * x for w, x in zip(weights, xs)) / total
    ym = sum(w * y for w, y in zip(weights, ys)) / total
    denominator = sum(w * (x - xm) ** 2 for w, x in zip(weights, xs))
    slope = (
        sum(w * (x - xm) * (y - ym) for w, x, y in zip(weights, xs, ys)) / denominator
    )
    return ym - slope * xm, slope


def threshold(low, high, weighting):
    a, b = fit(low, weighting)
    c, d = fit(high, weighting)
    if abs(b - d) < 1e-14:
        raise ValueError("parallel fitted lines have no finite intersection")
    return math.exp((c - a) / (b - d))


def analyze(groups):
    result = {}
    for weighting in METHODS:
        result[weighting] = {}
        for method, target in PAPER.items():
            low, high = (groups[(method, n)] for n in (72, 144))
            value = threshold(low, high, weighting)
            result[weighting][method] = {
                "threshold": value,
                "paper": target,
                "delta": value - target,
                "within_tolerance": abs(value - target) <= TOL,
                "n72": len(low),
                "n144": len(high),
            }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(load(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "input": str(args.input),
                "paper_targets": PAPER,
                "tolerance": TOL,
                "selection": "p<=0.0075; positive errors only; GraphQEC n=144 excludes p<=0.002",
                "weightings": result,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for weighting in METHODS:
            for method in PAPER:
                writer.writerow(
                    {
                        "weighting": weighting,
                        "method": method,
                        **result[weighting][method],
                    }
                )


if __name__ == "__main__":
    main()
