"""Exhaustive Fig. 4 embedding with only the located Fig. 8b CZ endpoint fixed."""

import argparse
import csv
import json
import math
from pathlib import Path

from mek_postselection import PAPER as RAW_PAPER, run_block

N = 10
METRICS = ("accept", "first", "second", "either")


def to_weight_basis(poly):
    """Convert coefficients of p**j to coefficients of p**w*(1-p)**(N-w)."""
    return [
        sum(a * math.comb(N - j, w - j) for j, a in enumerate(poly) if j <= w)
        for w in range(N + 1)
    ]


def to_power_basis(weights):
    """Expand the weight basis directly in powers of p."""
    out = [0.0] * (N + 1)
    for w, value in enumerate(weights):
        for k in range(N - w + 1):
            out[w + k] += value * math.comb(N - w, k) * (-1) ** k
    return out


def enumerate_circuit(label):
    rows = [dict.fromkeys(METRICS, 0.0) for _ in range(N + 1)]
    masks = []
    for mask in range(1 << N):
        values, _ = run_block(label, mask)
        weight = bin(mask).count("1")
        masks.append({"mask": mask, "weight": weight, **values})
        for metric in METRICS:
            rows[weight][metric] += values[metric]
    return rows, masks


def evaluate(coeff, p):
    return sum(c * p**w * (1 - p) ** (N - w) for w, c in enumerate(coeff))


def build():
    paper = {
        metric: to_weight_basis(RAW_PAPER[metric])
        for metric in ("accept", "first", "either")
    }
    paper["second"] = paper["first"][:]
    repaired, mask_rows = enumerate_circuit("corrected_b3")
    fig4, fig4_masks = enumerate_circuit("fig4")
    printed, printed_masks = enumerate_circuit("b3")
    rows = []
    max_weight_diff = max_power_diff = 0.0
    for w in range(N + 1):
        for metric in METRICS:
            weight_diff = repaired[w][metric] - paper[metric][w]
            paper_power = RAW_PAPER["first" if metric == "second" else metric]
            power_diff = to_power_basis([r[metric] for r in repaired])[w] - (
                paper_power[w] if w < len(paper_power) else 0.0
            )
            max_weight_diff = max(max_weight_diff, abs(weight_diff))
            max_power_diff = max(max_power_diff, abs(power_diff))
            rows.append(
                {
                    "weight": w,
                    "metric": metric,
                    "paper_weight_coefficient": paper[metric][w],
                    "repaired_weight_coefficient": repaired[w][metric],
                    "repaired_minus_paper": weight_diff,
                    "fig4_weight_coefficient": fig4[w][metric],
                    "printed_weight_coefficient": printed[w][metric],
                    "repaired_minus_fig4": repaired[w][metric] - fig4[w][metric],
                    "repaired_minus_printed": repaired[w][metric] - printed[w][metric],
                }
            )
    p = 0.01
    accept_paper = sum(c * p**i for i, c in enumerate(RAW_PAPER["accept"]))
    points = {}
    for metric in METRICS:
        raw = evaluate([r[metric] for r in repaired], p)
        ref = (
            accept_paper
            if metric == "accept"
            else sum(
                c * p**i
                for i, c in enumerate(
                    RAW_PAPER["first" if metric == "second" else metric]
                )
            )
        )
        points[metric] = {
            "paper": ref if metric == "accept" else ref / accept_paper,
            "repaired": raw
            if metric == "accept"
            else raw / evaluate([r["accept"] for r in repaired], p),
        }
        points[metric]["difference"] = (
            points[metric]["repaired"] - points[metric]["paper"]
        )
    return {
        "source": "arXiv:1204.4221v1 §III, Fig. 4, Fig. 8b",
        "tolerance": 1e-10,
        "enumerated_patterns": len(mask_rows),
        "revision": {"from": [0, 3], "to": [0, 2]},
        "max_abs_weight_basis_difference": max_weight_diff,
        "max_abs_power_basis_difference": max_power_diff,
        "weight_basis_pass": max_weight_diff <= 1e-10,
        "independent_power_basis_pass": max_power_diff <= 1e-10,
        "p_0_01": points,
        "mask_comparisons": {
            name: dict(
                max_abs_difference=max(
                    abs(m[k] - f[k])
                    for m, f in zip(mask_rows, baseline)
                    for k in METRICS
                ),
                disagreements=sum(
                    any(abs(m[k] - f[k]) > 1e-10 for k in METRICS)
                    for m, f in zip(mask_rows, baseline)
                ),
            )
            for name, baseline in (("fig4", fig4_masks), ("printed", printed_masks))
        },
        "comparison_rows": rows,
        "limitations": "Single round, ideal circuit gates, independent input Y noise; no multi-round recursion or intra-circuit noise.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    summary = {k: v for k, v in result.items() if k != "comparison_rows"}
    summary["comparison_file"] = "comparison.csv"
    args.output.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["comparison_rows"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparison_rows"])


if __name__ == "__main__":
    main()
