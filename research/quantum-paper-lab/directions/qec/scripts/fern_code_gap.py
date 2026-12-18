#!/usr/bin/env python3
"""Compare Fern Tables III/IV code gaps and finite-level gains to Unoptimized."""

import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PRINT = RESULTS / "fern-table-print-20261218"
JOINT = RESULTS / "fern-table-joint-20261218"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def half_last_place(text):
    prefix = text.split("(", 1)[0]
    places = len(prefix.partition(".")[2])
    return Decimal(1).scaleb(-places) / 2


def build_rows():
    printed = {
        (r["table"], r["level"], c): r[c]
        for r in read_csv(PRINT / "printed.csv")
        for c in ("five-qubit", "steane")
    }
    joint = json.loads((JOINT / "metrics.json").read_text(encoding="utf-8"))
    estimates = {
        (r["table"], str(r["level"]), r["code"]): r for r in joint["comparisons"]
    }
    # Distinct budget units must not be added to the independent-tree counts.
    high = json.loads((RESULTS / "fern-steane-high-20261217/metrics.json").read_text())
    for rec in high["comparisons"]:
        row = estimates[("IV", str(rec["level"]), "steane")]
        if row["estimate_pct"] != rec["calculated_percent"]:
            raise ValueError("different Steane estimates")
        row["budget"] = (
            f"{high['batches']} batches, {rec['tuples_per_level3_node']} tuples per level-3 node"
        )
    for r in read_csv(RESULTS / "fern-unoptimized-20261217/comparison.csv"):
        code = "five-qubit" if r["code"] == "five" else r["code"]
        estimates[(r["table"], "Unoptimized", code)] = dict(
            estimate_pct=r["calculated"]
        )
    rows = []

    def add(kind, table, level, code_a, code_b):
        other_level = level if kind == "five_minus_steane" else "Unoptimized"
        first, second = (table, level, code_a), (table, other_level, code_b)
        a, b = estimates[first], estimates[second]
        p_a, p_b = printed[first], printed[second]
        printed_gap = float(Decimal(p_a.split("(")[0]) - Decimal(p_b.split("(")[0]))
        va, vb = float(a["estimate_pct"]), float(b["estimate_pct"])
        se_a, se_b = float(a.get("se_pp") or 0), float(b.get("se_pp") or 0)
        h_a, h_b = float(half_last_place(p_a)), float(half_last_place(p_b))
        diff = va - vb
        rows.append(
            {
                "comparison": kind,
                "table": table,
                "level": level,
                "first": code_a,
                "second": code_b if other_level == level else "Unoptimized",
                "first_printed": p_a,
                "second_printed": p_b,
                "first_estimate_pct": va,
                "second_estimate_pct": vb,
                "gap_pp_first_minus_second": diff,
                "print_halfwidth_sum_pp": h_a + h_b,
                "printed_gap_pp": printed_gap,
                "local_minus_printed_gap_pp": diff - printed_gap,
                "printed_sign_resolved": abs(printed_gap) > h_a + h_b,
                "same_resolved_direction": printed_gap * diff > 0
                and abs(printed_gap) > h_a + h_b
                and abs(diff) > 3 * (se_a + se_b),
                "first_3se_pp": 3 * se_a,
                "second_3se_pp": 3 * se_b,
                "3se_halfwidth_sum_pp": 3 * (se_a + se_b),
                "gap_within_3se_halfwidth_sum": abs(diff) <= 3 * (se_a + se_b),
                "budget_first": a.get("budget"),
                "budget_second": b.get("budget"),
                "same_zero_level_input": level == "0",
                "infinity_inferred": False,
            }
        )

    for table in ("III", "IV"):
        for level in ("0", "1", "2", "3", "4", "5", "6", "7"):
            add("five_minus_steane", table, level, "five-qubit", "steane")
            if level != "0":
                for code in ("five-qubit", "steane"):
                    add("finite_minus_unoptimized", table, level, code, code)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    fields = list(rows[0])
    with (output.parent / "comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    result = {
        "paper": "Jesse Fern, arXiv:quant-ph/0703258v3, p.4 Tables III/IV",
        "scope": "finite levels 0-7: five-qubit minus Steane; levels 1-7 minus each code's Unoptimized value",
        "inputs": [
            "results/fern-table-print-20261218/printed.csv",
            "results/fern-table-joint-20261218/metrics.json",
            "results/fern-steane-high-20261217/metrics.json",
            "results/fern-unoptimized-20261217/comparison.csv",
        ],
        "uncertainty_rule": "printed half-last-place widths are added; 3SE widths are separately added, without assuming independence",
        "comparisons": rows,
        "counts": {
            "code_gap_rows": sum(r["comparison"] == "five_minus_steane" for r in rows),
            "finite_gain_rows": sum(
                r["comparison"] == "finite_minus_unoptimized" for r in rows
            ),
            "zero_level_shared_baseline_rows": sum(
                r["same_zero_level_input"] for r in rows
            ),
            "infinity_rows": 0,
        },
    }
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
