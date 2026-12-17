#!/usr/bin/env python3
"""Invert Shor–Smolin Table II fidelity bands to a common positive yield."""

import argparse
import csv
import json
from pathlib import Path

from shor_smolin import TABLE_II, TOLERANCE, threshold, yield_rate

ITERATIONS = 60


def row_intervals():
    out = []
    for k, f in TABLE_II:
        flo, fhi = max(0.5, f - TOLERANCE), min(1.0, f + TOLERANCE)
        # D is monotone increasing with f; endpoint yields invert the whole band.
        raw_lo, raw_hi = yield_rate(k, flo), yield_rate(k, fhi)
        # The searched parameter is explicitly nonnegative; intersect the
        # inverted interval with that domain instead of admitting negative D.
        dlo, dhi = max(0.0, raw_lo), raw_hi
        out.append(
            {
                "k": k,
                "f_table": f,
                "f_low": flo,
                "f_high": fhi,
                "yield_low": dlo,
                "yield_high": dhi,
                "raw_yield_low": raw_lo,
                "raw_yield_high": raw_hi,
                "trunc_low": k * dlo,
                "trunc_high": k * dhi,
                "baseline": k == 1,
            }
        )
    return out


def solve(rows, key="yield"):
    """Maximum overlap for one strictly positive floor, including ties."""
    bands = {r["k"]: (r[key + "_low"], r[key + "_high"]) for r in rows}
    # The upper endpoint of the intersection also realizes its full coverage.
    groups = {
        tuple(k for k, (a, b) in bands.items() if a <= x <= b)
        for _, x in bands.values()
        if x > 0
    }
    best = max(map(len, groups), default=0)
    winners = []
    for ks in groups:
        if len(ks) == best:
            winners.append(
                {
                    key + "_low": max(bands[k][0] for k in ks),
                    key + "_high": min(bands[k][1] for k in ks),
                    "rows": list(ks),
                }
            )
    winners.sort(key=lambda x: (x[key + "_low"], x["rows"]))
    chosen = winners[0]["rows"] if winners else []
    conflicts = [[i] for i, (_, b) in bands.items() if b <= 0]
    if not conflicts:
        conflicts = [
            [i, j]
            for i, (a, b) in bands.items()
            for j, (c, d) in bands.items()
            if i < j and max(a, c) > min(b, d)
        ]
    return {
        "max_rows": best,
        "best_intervals": winners,
        "chosen_rows": chosen,
        "excluded_rows": [k for k in bands if k not in chosen],
        "minimum_incompatible_instances": conflicts,
        "zero_yield_rows": [k for k, (a, b) in bands.items() if a <= 0 <= b],
    }


def run():
    rows = row_intervals()
    optimum = solve(rows)
    per_block = solve(rows, "trunc")
    # Direct zero-threshold baseline means comparing at f=f_table without an
    # imposed positive shared floor; retain whether each table point yields >0.
    for row in rows:
        row["yield_at_table"] = yield_rate(row["k"], row["f_table"])
        row["calculated_threshold"] = threshold(row["k"])
        row["threshold_delta"] = row["calculated_threshold"] - row["f_table"]
        row["positive_at_table"] = row["yield_at_table"] > 0
    return {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Table II p.11",
        "source_url": "https://arxiv.org/pdf/quant-ph/9604006v2#page=11",
        "model_source": "Table I recursion in scripts/shor_smolin.py",
        "tolerance_fidelity_absolute": TOLERANCE,
        "method": "Invert each closed fidelity band, then maximize overlap of per-row yield intervals with one constant D; separately maximize overlap under one common kD.",
        "precision": {
            "bisection_iterations": ITERATIONS,
            "endpoint_comparison_epsilon": 0,
        },
        "optimization": optimum,
        "block_optimization": per_block,
        "rows": rows,
        "limitations": [
            "The common positive yield and continuous truncation parameter are diagnostic assumptions, not a mechanism or selection rule stated in the paper.",
            "The old fidelity tolerance bounds table-value intervals; it does not establish authors' internal precision.",
            "Double precision endpoint calculations; no statistical uncertainty is modeled.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = run()
    dest.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    fields = [
        "k",
        "baseline",
        "f_table",
        "calculated_threshold",
        "threshold_delta",
        "f_low",
        "f_high",
        "yield_low",
        "yield_high",
        "trunc_low",
        "trunc_high",
        "yield_at_table",
        "positive_at_table",
    ]
    with dest.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: row[k] for k in fields} for row in result["rows"])


if __name__ == "__main__":
    main()
