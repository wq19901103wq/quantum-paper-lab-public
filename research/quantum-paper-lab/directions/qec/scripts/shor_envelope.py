#!/usr/bin/env python3
"""Extend the Shor–Smolin Fig. 3 upper-envelope scan to larger block lengths."""

import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

import shor_order as prior
from shor_smolin import yield_rate

OLD_SWITCHES = [(5, 3, 0.810004735745), (3, 1, 0.811101997025)]
FINITE_TAIL_MAX = 40


def bisection(a, b, k1, k2):
    fa = yield_rate(k1, a) - yield_rate(k2, a)
    while b - a > 1e-12:
        m = (a + b) / 2
        fm = yield_rate(k1, m) - yield_rate(k2, m)
        if fa * fm <= 0:
            b = m
        else:
            a, fa = m, fm
    return (a + b) / 2


def tail_bound():
    # 1-h2((1+x)/2) <= x via the entropy chord on [1/2,1].
    f = Fraction(str(prior.F_HI))
    c = f - (1 - f) / 3
    k = FINITE_TAIL_MAX + 1
    return c**k / k


def calculate():
    fs = [
        prior.F_LO + (prior.F_HI - prior.F_LO) * i / prior.SCAN_STEPS
        for i in range(prior.SCAN_STEPS + 1)
    ]
    ks = list(range(1, FINITE_TAIL_MAX + 1))
    curves = {k: [yield_rate(k, f) for f in fs] for k in ks}
    # Each fixed-k yield is increasing. Compare opposite ends, not just equal f.
    clearance = min(
        max([prior.Y_LO] + [curves[k][i] for k in range(1, 8)])
        - max(curves[k][i + 1] for k in range(8, FINITE_TAIL_MAX + 1))
        for i in range(prior.SCAN_STEPS)
    )
    leaders = []
    for i, f in enumerate(fs):
        positive = [
            (curves[k][i], k) for k in ks if prior.Y_LO <= curves[k][i] <= prior.Y_HI
        ]
        leaders.append(max(positive)[1] if positive else None)
    switches = []
    for i in range(prior.SCAN_STEPS):
        left, right = leaders[i], leaders[i + 1]
        if left is not None and right is not None and left != right:
            root = bisection(fs[i], fs[i + 1], left, right)
            switches.append(
                {
                    "k_left": left,
                    "k_right": right,
                    "f": root,
                    "yield": yield_rate(left, root),
                }
            )
    samples = []
    for f in (prior.F_LO, 0.810710375, prior.F_HI):
        vals = [(yield_rate(k, f), k) for k in ks]
        positive = [(v, k) for v, k in vals if v > 0]
        samples.append(
            {
                "f": f,
                "winner_positive": max(positive)[1] if positive else None,
                "top_yield": max(v for v, k in vals),
                "k1_yield": yield_rate(1, f),
            }
        )
    near = []
    for k in range(8, FINITE_TAIL_MAX + 1):
        peak = max(zip(curves[k], fs))
        near.append({"k": k, "max_yield": peak[0], "at_f": peak[1]})
    return {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Fig. 3 p.13; Table I p.11",
        "method": "Table I bilateral-XOR D=(1-S)/k; finite binary64 grid scan and bisection",
        "scope": {
            "f": [prior.F_LO, prior.F_HI],
            "yield_plot": [prior.Y_LO, prior.Y_HI],
            "k_evaluated": [1, FINITE_TAIL_MAX],
            "scan_intervals": prior.SCAN_STEPS,
            "root_width": 1e-12,
            "tail_proof": "C^k/k below plot floor for k>=41",
        },
        "old_switches": [
            {"k_left": a, "k_right": b, "f": f} for a, b, f in OLD_SWITCHES
        ],
        "new_switches": switches,
        "sampled_winners": samples,
        "finite_k8_40_peak": near,
        "tail_logic": {
            "minimum_endpoint_clearance": clearance,
            "upper_bound_k_ge_41": float(tail_bound()),
            "below_k1_threshold": "Existing shor_tail.py establishes nonpositive yield under its certified threshold conditions.",
            "above_k1_threshold": "k=8..40: monotone endpoint screen. k>=41: entropy chord upper bound.",
            "conclusion": "The analytic upper bound applies to the visible frame only.",
        },
        "limitations": [
            "Finite sign-change scans can miss tangencies.",
            "Binary64 calculations are numerical, not outward interval bounds.",
            "No classification outside the plotted frame.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with (args.output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["kind", "k_left", "k_right", "f", "yield", "note"])
        for row in result["new_switches"]:
            writer.writerow(
                [
                    "extended_envelope_switch",
                    row["k_left"],
                    row["k_right"],
                    f"{row['f']:.12g}",
                    f"{row['yield']:.12g}",
                    "k=1..40 grid",
                ]
            )
        for row in result["sampled_winners"]:
            writer.writerow(
                [
                    "sampled_winner",
                    row["winner_positive"] or "",
                    "",
                    f"{row['f']:.12g}",
                    f"{row['top_yield']:.12g}",
                    "finite k=1..40",
                ]
            )
        for row in result["finite_k8_40_peak"]:
            writer.writerow(
                [
                    "finite_k_peak",
                    row["k"],
                    "",
                    f"{row['at_f']:.12g}",
                    f"{row['max_yield']:.12g}",
                    "finite scan only",
                ]
            )


if __name__ == "__main__":
    main()
