"""Joint same-pump and continuous-threshold diagnosis for broadband Figs. 5-6."""

import argparse
import csv
import json
from pathlib import Path

from math import sqrt

from broadband_pump import (EPSILONS, PEAKS, THRESHOLD, WIDTHS, bandwidth,
                            fidelity, interval, tolerance)

WIDTH_TOL = tolerance("bandwidth", 1.0)


def paired_widths(common, width6):
    """Exact Fig. 5 width range with both peaks, a shared threshold and Fig. 6 width."""
    lo, hi = common
    low6, high6 = width6 - WIDTH_TOL, width6 + WIDTH_TOL
    # This sufficient condition makes the derivative in pump negative on the box.
    if lo <= 0 or low6 <= 0 or 3*hi**2 >= 1 + (low6/2)**2:
        raise ValueError("Cannot use the monotone branch here")

    def paired(e, w):
        d = 1 + e*e
        w5 = 2*sqrt((d+(w/2)**2)**2 / (2*e) - d)
        t = fidelity(6, e, w/2)
        if abs(fidelity(5, e, w5/2) - t) > 1e-13:
            raise ArithmeticError("Inconsistent threshold")
        return w5

    return [paired(hi, low6), paired(lo, high6)]


def envelope_for(groups):
    """Necessary threshold outer envelope; endpoint pumps can differ."""
    lows, highs = [], []
    for group in groups:
        eps = group["nominal_epsilon"]
        lo, hi = group["common_pump_interval"]
        for figure in (5, 6):
            width = group["paper"][str(figure)]["bandwidth"]
            lows.append((f"{figure}/{eps} lower", fidelity(figure, lo, (width + WIDTH_TOL) / 2)))
            highs.append((f"{figure}/{eps} upper", fidelity(figure, hi, max(0.0, width - WIDTH_TOL) / 2)))
    lower = max(lows, key=lambda x: x[1])
    upper = min(highs, key=lambda x: x[1])
    return {
        "lower": {"source": lower[0], "value": lower[1]},
        "upper": {"source": upper[0], "value": upper[1]},
        "width": upper[1] - lower[1],
        "nonempty_necessary_condition": lower[1] <= upper[1],
        "interpretation": "Necessary outer bound only: lower and upper use opposite ends of the allowed pump interval; overlap is not sufficient.",
    }


def run():
    rows, groups = [], []
    for i, eps in enumerate(EPSILONS):
        pints = {fig: interval(fig, "peak", PEAKS[fig][i]) for fig in (5, 6)}
        common = (max(v[0] for v in pints.values()), min(v[1] for v in pints.values()))
        if common[0] > common[1]:
            raise ArithmeticError("peak constraints have no common pump")
        group = {
            "nominal_epsilon": eps,
            "paper": {str(fig): {"peak": PEAKS[fig][i], "bandwidth": WIDTHS[fig][i]} for fig in (5, 6)},
            "peak_epsilon_intervals": {str(fig): list(v) for fig, v in pints.items()},
            "common_pump_interval": list(common),
            "peak_common_pump_exists": True,
            "nominal": {},
            "bandwidth_over_common_pump_interval": {},
        }
        for fig in (5, 6):
            p, peak_printed = WIDTHS[fig][i], PEAKS[fig][i]
            old_width = bandwidth(fig, eps)
            wl, wu = bandwidth(fig, common[0]), bandwidth(fig, common[1])
            feasible = [max(wl, p - WIDTH_TOL), min(wu, p + WIDTH_TOL)]
            item = {
                "figure": fig,
                "epsilon": eps,
                "paper_peak": peak_printed,
                "calculated_peak": fidelity(fig, eps, 0.0),
                "peak_delta": fidelity(fig, eps, 0.0) - peak_printed,
                "paper_bandwidth": p,
                "calculated_bandwidth_at_0.51": old_width,
                "bandwidth_delta_at_0.51": old_width - p,
                "within_old_bandwidth_tolerance": abs(old_width - p) <= WIDTH_TOL,
                "bandwidth_range_under_peak_common_pump": [wl, wu],
                "bandwidth_range_intersection_with_paper_tolerance": feasible if feasible[0] <= feasible[1] else None,
                "common_peak_pump_interval": list(common),
            }
            rows.append(item)
            group["nominal"][str(fig)] = {
                "calculated_peak": item["calculated_peak"],
                "peak_delta": item["peak_delta"],
                "calculated_bandwidth_at_0.51": old_width,
                "bandwidth_delta_at_0.51": old_width - p,
                "within_old_bandwidth_tolerance": item["within_old_bandwidth_tolerance"],
            }
            group["bandwidth_over_common_pump_interval"][str(fig)] = {
                "range": [wl, wu],
                "paper_tolerance_range": [p - WIDTH_TOL, p + WIDTH_TOL],
                "overlap": item["bandwidth_range_intersection_with_paper_tolerance"],
            }
        group["joint_threshold_outer_bound"] = envelope_for([group])
        left, right = paired_widths(common, WIDTHS[6][i])
        p = WIDTHS[5][i]
        group["paired_width5"] = {
            "range": [left, right],
            "paper_range": [p-WIDTH_TOL, p+WIDTH_TOL],
            "overlap": max(left, p-WIDTH_TOL) <= min(right, p+WIDTH_TOL),
            "gap": max(0.0, p-WIDTH_TOL-right, left-p-WIDTH_TOL),
        }
        groups.append(group)
    all_envelope = envelope_for(groups)
    old_grid = []
    for row in rows:
        fig, eps = row["figure"], row["epsilon"]
        index = 0
        while fidelity(fig, eps, (index+1)/10) >= THRESHOLD:
            index += 1
        grid_width = index/5
        old_grid.append({"figure": fig, "epsilon": eps, "paper": row["paper_bandwidth"],
                         "calculated_grid_width": grid_width, "delta": grid_width - row["paper_bandwidth"]})
    return {
        "source": "van Loock, Braunstein & Kimble, Phys. Rev. A 62, 022309 (2000), Figs. 5-6",
        "scope": "Joint same-pump and common continuous-threshold diagnosis; post-hoc, not a change to reproduction status.",
        "conditions": {
            "fig5": "lossless direct, F=1/[2-4e/((1+e)^2+w^2)]",
            "fig6": "lossless exchange, F=1/[1+2AB/(A^2+B^2)]",
            "A": "(1+e)^2+w^2", "B": "(1-e)^2+w^2",
            "pump_domain": "0 < epsilon <= 1",
            "paper_threshold": THRESHOLD, "paper_bandwidth_tolerance": WIDTH_TOL,
            "peak_rounding": "printed last-digit half width; exact F=1 uses 1e-9",
            "baseline": "classical F=0.5; no training/random sampling/selection",
            "old_grid": "step 0.1 from zero, last passing point; diagnostic only",
        },
        "groups": groups,
        "all_five_joint_threshold_outer_bound": all_envelope,
        "old_step_0.1": old_grid,
        "summary": {
            "nominal_peak_checks_passed": sum(abs(r["peak_delta"]) <= tolerance("peak", r["paper_peak"]) for r in rows),
            "nominal_peak_checks_total": len(rows),
            "nominal_bandwidth_checks_passed_at_0.51": sum(r["within_old_bandwidth_tolerance"] for r in rows),
            "nominal_bandwidth_checks_total": len(rows),
            "step_0.1_checks_passed": sum(abs(r["delta"]) <= WIDTH_TOL for r in old_grid),
            "paired_groups_with_overlap": sum(g["paired_width5"]["overlap"] for g in groups),
            "experience": "The two peak intervals must first overlap to define one pump. Continuous threshold bounds use monotonicity; separate pump endpoints create a necessary outer bound, not a sufficient witness.",
            "unresolved": "The paper does not specify the bandwidth extraction rule finely enough to infer its actual threshold or hidden pump; empty necessary bounds rule out this joint relaxation under stated tolerances, while nonempty bounds alone do not prove feasibility.",
        },
    }, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="write metrics.json and sibling comparison.csv")
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ("figure", "epsilon", "paper_peak", "calculated_peak", "peak_delta", "paper_bandwidth",
                  "calculated_bandwidth_at_0.51", "bandwidth_delta_at_0.51", "within_old_bandwidth_tolerance",
                  "common_peak_pump_interval", "bandwidth_range_under_peak_common_pump")
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(row[k], separators=(",", ":")) if isinstance(row[k], (list, dict)) else row[k] for k in fields})


if __name__ == "__main__":
    main()
