#!/usr/bin/env python3
"""Strictly compare Shor–Smolin Table II rounding windows and Fig. 3 onset."""

import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

import shor_smolin as model
import shor_tail as cert

HERE = Path(__file__).resolve().parents[1]
TABLE = HERE / "results/shor-smolin-20261217/comparison.csv"
POINTS = HERE / "results/shor-smolin-20261217/figure-points.csv"
FIGURE = HERE / "results/shor-smolin-20261217/figure.csv"
GEOMETRY = HERE / "results/shor-smolin-20261217/geometry.csv"
TABLE_TOLERANCE = Fraction(1, 20_000)
HALF_WIDTH = 2.0
X0, X1, F0, F1 = 572, 2033, 0.8095, 0.815
Y0, Y1, R0, R1 = 601, 2345, 1e-1, 1e-6


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def sign_label(k, f):
    lo, hi = cert._sign_interval(k, f)
    return {
        "lower_scaled": str(lo),
        "upper_scaled": str(hi),
        "sign": "positive" if lo > 0 else "negative" if hi < 0 else "unresolved",
    }


def table_analysis():
    rows = []
    for row in read_csv(TABLE):
        k, printed = int(row["condition"].split("=")[1]), Fraction(row["paper"])
        low, high = printed - TABLE_TOLERANCE, printed + TABLE_TOLERANCE
        sl, sh = sign_label(k, low), sign_label(k, high)
        root = Fraction(row["calculated"])
        rows.append(
            {
                "k": k,
                "printed": str(printed),
                "window": [str(low), str(high)],
                "s_minus_1_at_window_endpoints": [sl, sh],
                "root_interval_relation": (
                    "inside"
                    if sl["sign"] == "positive" and sh["sign"] == "negative"
                    else "below"
                    if sl["sign"] == "negative" and sh["sign"] == "negative"
                    else "above"
                    if sl["sign"] == "positive" and sh["sign"] == "positive"
                    else "not_certified"
                ),
                "continuous_root": row["calculated"],
                "root_minus_printed": float(root - printed),
                "rounding_can_explain": sl["sign"] == "positive"
                and sh["sign"] == "negative",
            }
        )
    return rows


def figure_analysis():
    points = read_csv(POINTS)
    by_k = {k: [] for k in range(1, 8)}
    for row in points:
        k, x, y = int(row["k"]), float(row["x"]), float(row["y"])
        if X0 <= x <= X1 and Y0 <= y <= Y1:
            f = F0 + (x - X0) * (F1 - F0) / (X1 - X0)
            apparent_rate = 10 ** (-1 - (y - Y0) * 5 / (Y1 - Y0))
            by_k[k].append((x, y, f, apparent_rate))
    thresholds = {
        int(r["condition"].split("=")[1]): float(r["calculated"])
        for r in read_csv(TABLE)
    }
    old_fig = read_csv(FIGURE)
    old_geo = read_csv(GEOMETRY)
    out = []
    for k, values in by_k.items():
        if not values:
            continue
        first = values[0]
        lowest = min(values, key=lambda p: p[1])
        at_onset = model.yield_rate(k, first[2])
        n = [r for r in old_fig if int(r["k"]) == k]
        g = [r for r in old_geo if int(r["k"]) == k]
        residual = [r for r in g if r["rounding_and_radial"] == "False"]
        out.append(
            {
                "k": k,
                "continuous_zero_yield_f": thresholds[k],
                "figure_x_at_zero_yield": X0
                + (thresholds[k] - F0) * (X1 - X0) / (F1 - F0),
                "first_in_frame_point": {
                    "x": first[0],
                    "y": first[1],
                    "f": first[2],
                    "paper_rate_from_log_axis": first[3],
                },
                "first_point_is_right_of_zero": first[2] > thresholds[k],
                "first_point_x_minus_zero_px": first[0]
                - (X0 + (thresholds[k] - F0) * (X1 - X0) / (F1 - F0)),
                "local_rate_at_first_point": at_onset,
                "paper_over_local_rate_at_first_point": first[3] / at_onset,
                "paper_minus_local_at_first_point": first[3] - at_onset,
                "lowest_y_visible_point": {
                    "x": lowest[0],
                    "y": lowest[1],
                    "f": lowest[2],
                    "paper_rate": lowest[3],
                },
                "frame_point_count": len(values),
                "prior_pointwise_pass_count": sum(r["within"] == "True" for r in n),
                "prior_pointwise_total": len(n),
                "outside_rounding_plus_2px_geometry_count": len(residual),
                "interpretation": "仅在裁切框内可见的路径坐标；图框外负产率没有对数坐标，半线宽取2个EPS坐标单位。",
            }
        )
    return out


def calculate():
    table = table_analysis()
    figure = figure_analysis()
    impossible = [r["k"] for r in table if not r["rounding_can_explain"]]
    return {
        "paper": "Shor and Smolin, arXiv:quant-ph/9604006v2, Table I/II and Fig. 3",
        "method": "Table-I Werner Bell-label propagation; exact rational endpoints and outward-rounded entropy intervals from shor_tail.py",
        "table_rounding_window": "printed four-decimal value ±0.00005, endpoints included; root inclusion certified from strict signs",
        "table_rows": table,
        "rounding_impossible_k": impossible,
        "fig3": {
            "axis_frame": {
                "x": [X0, X1],
                "f": [F0, F1],
                "y": [Y0, Y1],
                "rate": [R0, R1],
                "half_line_width_px": HALF_WIDTH,
            },
            "rows": figure,
            "zero_order_k1_to_7": [
                r["k"]
                for r in sorted(figure, key=lambda x: x["continuous_zero_yield_f"])
            ],
            "limits": "Rendered point centers are discrete archived EPS coordinates. Clipped negative yield is not log-plottable; first visible point and half-line width cannot identify the author's unsaved sampling grid or spline settings.",
        },
        "inputs": [
            "scripts/shor_rate_brackets.py",
            "scripts/shor_tail.py",
            "scripts/shor_smolin.py",
            "results/shor-smolin-20261217/comparison.csv",
            "results/shor-smolin-20261217/figure-points.csv",
            "results/shor-smolin-20261217/figure.csv",
            "results/shor-smolin-20261217/geometry.csv",
        ],
        "paper_reproduced": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        fields = [
            "k",
            "printed",
            "window_low",
            "window_high",
            "S_minus_1_low_sign",
            "S_minus_1_high_sign",
            "root_interval_relation",
            "continuous_root",
            "root_minus_printed",
            "rounding_can_explain",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r in result["table_rows"]:
            writer.writerow(
                {
                    "k": r["k"],
                    "printed": r["printed"],
                    "window_low": r["window"][0],
                    "window_high": r["window"][1],
                    "S_minus_1_low_sign": r["s_minus_1_at_window_endpoints"][0]["sign"],
                    "S_minus_1_high_sign": r["s_minus_1_at_window_endpoints"][1][
                        "sign"
                    ],
                    "root_interval_relation": r["root_interval_relation"],
                    "continuous_root": r["continuous_root"],
                    "root_minus_printed": f"{r['root_minus_printed']:.12g}",
                    "rounding_can_explain": str(r["rounding_can_explain"]).lower(),
                }
            )


if __name__ == "__main__":
    main()
