"""Finite-range entropy-bound extension of Fern--Whaley Table VI."""

import argparse
import csv
import json
from pathlib import Path

import fern_independent as fi

MAX_OUTER = 512
SCAN_TOL = 1e-8


def calculate():
    rows = []
    for inner, winner, paper in fi.TABLE:
        p = fi.threshold(inner, winner)
        excluded = []
        candidates = []
        for outer in range(1, MAX_OUTER + 1):
            d = fi.logical_residual(inner, outer, p, details=True, tolerance=SCAN_TOL)
            # residual = H-1 is enclosed by [residual-tail, residual].
            lower = d["residual"] - d["tail_bound"]
            if outer != winner and lower > 0:
                excluded.append(outer)
            else:
                candidates.append(outer)
        # Preserve the reference length despite residual rounding at its root.
        if winner not in candidates:
            candidates.append(winner)
        candidates.sort()
        roots = [(m, fi.threshold(inner, m)) for m in candidates]
        best_m, best_p = max(roots, key=lambda item: item[1])
        rows.append(
            {
                "n1": inner,
                "paper_n2": winner,
                "paper_percent": paper,
                "calculated_percent": 100 * p,
                "delta_percentage_points": 100 * p - paper,
                "tolerance_percentage_points": fi.TABLE_TOLERANCE_PERCENT,
                "passed": abs(100 * p - paper) <= fi.TABLE_TOLERANCE_PERCENT,
                "best_n2_1_to_512": best_m,
                "best_percent_1_to_512": 100 * best_p,
                "screened_intervals": intervals(excluded),
                "unexcluded_candidates_1_to_512": candidates,
                "unexcluded_tail": "n2 >= 513 (no infinite-tail proof)",
                "at_reference_p": p,
                "reference_residual_bounds_candidates": [
                    {
                        "n2": m,
                        **{
                            k: fi.logical_residual(
                                inner,
                                m,
                                p,
                                details=True,
                                tolerance=fi.ENTROPY_TOLERANCE,
                            )[k]
                            for k in ("residual", "tail_bound")
                        },
                    }
                    for m in candidates
                ],
            }
        )
    return {
        "paper": "Fern and Whaley, arXiv:0708.1597v3, Table VI, p.6",
        "scope": "Independent X/Z noise; fixed finite outer lengths 1..512",
        "metric": "p (%) at syndrome-averaged H(X,Z|S)=1 bit",
        "model": "qX=qZ=p independently; n1 bit-flip inner code, n2 phase-flip outer code; all syndromes retained",
        "baseline_percent": fi.BASELINE_PERCENT,
        "tolerance_percentage_points": fi.TABLE_TOLERANCE_PERCENT,
        "range": [1, MAX_OUTER],
        "screening_entropy_remainder": SCAN_TOL,
        "selection": "highest unrounded threshold within 1..512; screen at the unrounded table-length root using a series remainder estimate in binary64",
        "infinite_tail_proven": False,
        "rows": rows,
    }


def intervals(values):
    if not values:
        return []
    out, start, prev = [], values[0], values[0]
    for x in values[1:]:
        if x != prev + 1:
            out.append([start, prev])
            start = x
        prev = x
    out.append([start, prev])
    return out


def write(output, result):
    p = Path(output)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    with p.with_name("comparison.csv").open("w", newline="") as f:
        fields = (
            "n1",
            "paper_n2",
            "paper_percent",
            "calculated_percent",
            "delta_percentage_points",
            "tolerance_percentage_points",
            "passed",
            "best_n2_1_to_512",
            "best_percent_1_to_512",
            "screened_intervals",
            "unexcluded_candidates_1_to_512",
            "unexcluded_tail",
        )
        w = csv.DictWriter(
            f, fieldnames=fields, lineterminator="\n", extrasaction="ignore"
        )
        w.writeheader()
        for row in result["rows"]:
            w.writerow(
                {
                    **row,
                    "screened_intervals": json.dumps(row["screened_intervals"]),
                    "unexcluded_candidates_1_to_512": json.dumps(
                        row["unexcluded_candidates_1_to_512"]
                    ),
                }
            )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    result = calculate()
    write(args.output, result)
    print(
        json.dumps(
            [
                {
                    "n1": r["n1"],
                    "best_n2": r["best_n2_1_to_512"],
                    "candidate_count": len(r["unexcluded_candidates_1_to_512"]),
                }
                for r in result["rows"]
            ]
        )
    )


if __name__ == "__main__":
    main()
