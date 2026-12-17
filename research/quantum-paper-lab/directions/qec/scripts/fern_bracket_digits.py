"""Unified audit of parenthetical digits in Fern Tables III and IV."""

import argparse
import csv
import json
from pathlib import Path


HERE = Path(__file__).resolve().parents[1]
INPUT_FILES = [
    "results/fern-five-cells-20261217/metrics.json",
    "results/fern-steane-high-20261217/metrics.json",
]
TOLERANCE_PP = 0.0005


def load_inputs():
    return [json.loads((HERE / path).read_text()) for path in INPUT_FILES]


def bracket_interval(printed):
    base, digits = printed.split("(")
    digit = int(digits.rstrip(")"))
    place = 10.0 ** (-len(base.split(".")[1]) - 1)
    center = float(base) + digit * place
    return center - place / 2, center + place / 2, center


def compare(inputs):
    five, steane = inputs
    rows = []
    for code, data in (("five-qubit", five), ("steane", steane)):
        for item in data["comparisons"]:
            level = item["level"]
            if code == "five-qubit":
                table, printed, estimate = (
                    item["table"],
                    item["paper"],
                    item["local_pct"],
                )
            else:
                table, printed, estimate = (
                    "IV",
                    steane["printed_percent"][str(level)],
                    item["calculated_percent"],
                )
            ref = float(printed.split("(")[0])
            lo, hi, center = bracket_interval(printed)
            delta = estimate - ref
            se = item["se_pp"]
            passed = abs(delta) <= TOLERANCE_PP and 3 * se <= TOLERANCE_PP
            if passed != item["passed"] or abs(item["three_se_pp"] - 3 * se) > 1e-14:
                raise ValueError("recalculated statistic differs from archive")
            distance = max(lo - estimate, 0.0, estimate - hi)
            gap = max(0.0, distance - 3 * se)
            rows.append(
                dict(
                    table=table,
                    level=level,
                    code=code,
                    printed=printed,
                    reference_pct=ref,
                    local_pct=estimate,
                    delta_pp=delta,
                    se_pp=se,
                    three_se_pp=3 * se,
                    primary_pass=passed,
                    next_digit_center_pct=center,
                    next_digit_interval_lo_pct=lo,
                    next_digit_interval_hi_pct=hi,
                    next_digit_interval_overlaps_3se=gap == 0,
                    standardized_min_gap_1se=distance / se,
                    three_se_interval_gap_pp=gap,
                    three_se_gap_over_1se=gap / se,
                    interval_gap_pp=distance,
                )
            )
    return rows


def summarize(rows):
    def label(r):
        return f"Table {r['table']} {r['code']} level {r['level']}"

    def group(items):
        peak = max(r["three_se_gap_over_1se"] for r in items)
        worst = [label(r) for r in items if r["three_se_gap_over_1se"] == peak]
        point = max(items, key=lambda r: r["standardized_min_gap_1se"])
        return dict(
            total_cells=len(items),
            primary_pass=sum(r["primary_pass"] for r in items),
            next_digit_intervals_overlapping_3se=sum(
                r["next_digit_interval_overlaps_3se"] for r in items
            ),
            point_estimates_inside_rounding_interval=sum(
                r["interval_gap_pp"] == 0 for r in items
            ),
            all_interval_gaps_zero=peak == 0,
            worst_standardized_gap_1se=peak,
            unique_worst_cell=worst[0] if len(worst) == 1 else None,
            max_point_estimate_distance_over_1se=point["standardized_min_gap_1se"],
            max_point_distance_cell=label(point),
            nonoverlap_with_local_3se=[
                label(r) for r in items if not r["next_digit_interval_overlaps_3se"]
            ],
        )

    return {
        **group(rows),
        "by_code": {
            code: group([r for r in rows if r["code"] == code])
            for code in ("five-qubit", "steane")
        },
    }


def build_report():
    inputs = load_inputs()
    rows = compare(inputs)
    return {
        "paper": "Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation",
        "paper_version": "arXiv:quant-ph/0703258v3",
        "source_locator": "p.4 Tables III and IV",
        "input_files": INPUT_FILES,
        "primary_rule": "bracket-prefix printed value; abs(delta_pp) <= 0.0005 and 3SE_pp <= 0.0005",
        "secondary_rule": "bracket digit treated as next digit; preserve its half-last-place rounding interval",
        "tolerance_pp": TOLERANCE_PP,
        "summary": summarize(rows),
        "comparison_count": len(rows),
        "comparisons": rows,
        "paper_reproduced": False,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    columns = list(report["comparisons"][0])
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(report["comparisons"])


if __name__ == "__main__":
    main()
