#!/usr/bin/env python3
"""Modulo-four count diagnostic for archived Colmenarez Fig. 5 plus points."""

import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
INPUT = HERE / "results/colmenarez-exact-20261217/comparison.csv"
N = 40_000_000
TOL = 1e-4


def count_range(q, n, rel_tol=TOL):
    if q <= 0:
        return 0, 0
    return max(0, math.ceil(n * q * (1 - rel_tol) - 1e-12)), math.floor(
        n * q * (1 + rel_tol) + 1e-12
    )


def mod4_conditional(q, n, lo, hi):
    if (
        not (0 <= lo <= hi <= n and 0 <= q <= 1)
        or (q == 0 and lo > 0)
        or (q == 1 and hi < n)
    ):
        raise ValueError("invalid or zero probability interval")
    mode = min(n, int((n + 1) * q))
    anchor = min(max(mode, lo), hi)
    weights = {anchor: 1.0}
    p = 1 - q
    k = anchor
    w = 1.0
    while k > lo:
        w *= k * p / ((n - k + 1) * q)
        k -= 1
        weights[k] = w
    k = anchor
    w = 1.0
    while k < hi:
        w *= (n - k) * q / ((k + 1) * p)
        k += 1
        weights[k] = w
    bins = [math.fsum(v for k, v in weights.items() if k % 4 == r) for r in range(4)]
    total = math.fsum(bins)
    return [v / total for v in bins]


def analyze():
    with INPUT.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 362:
        raise ValueError(f"expected 362 rows; got {len(rows)}")
    out = []
    for row in rows:
        q = float(row["paper_rate"])
        lo, hi = count_range(q, N)
        if [lo, hi] != json.loads(row["author_40000000_possible_errors"]):
            raise ValueError("original interval mismatch")
        residues = [r for r in range(4) if any(k % 4 == r for k in range(lo, hi + 1))]
        probs = mod4_conditional(q, N, lo, hi)
        out.append(
            {
                "layout": row["layout"],
                "scheme": row["scheme"],
                "d": int(row["d"]),
                "index": int(row["index"]),
                "paper_rate": q,
                "count_lo": lo,
                "count_hi": hi,
                "width": hi - lo + 1,
                "residues_present": residues,
                "forced_multiple_of_4": residues == [0],
                "conditional_mod4_probabilities": probs,
                "conditional_p_mod4_zero": probs[0],
            }
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = analyze()
    forced = sum(r["forced_multiple_of_4"] for r in rows)
    reps = [
        min(rows, key=lambda r: r["width"]),
        max(rows, key=lambda r: r["width"]),
        next(
            r
            for r in rows
            if (r["layout"], r["scheme"], r["d"], r["index"])
            == ("rotated", "ME", 11, 5)
        ),
    ]
    summary = {
        "paper_id": "arxiv:2601.05113",
        "doi": "10.1038/s41534-026-01362-4",
        "scope": "362 preprint Fig. 5 plus-state coordinates; formal S4 journal_worst excluded",
        "denominator": N,
        "relative_reading_tolerance": TOL,
        "forced_multiple_of_4_intervals": forced,
        "intervals_admitting_other_residues": len(rows) - forced,
        "conditional_binomial": "exact recurrence P(K mod 4 | interval), K~Binomial(N,paper_rate)",
        "independence_scope": "within-point only; no cross-point independence assumed",
        "paper_reproduced": False,
        "details_file": "comparison.csv",
        "representative_points": reps,
    }
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    fields = list(rows[0])
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
