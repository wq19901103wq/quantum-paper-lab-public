"""Invert rounded Fig. 5/6 bandwidth and peak values to pump intervals."""

import argparse
import csv
import json
from pathlib import Path

EPSILONS = (0.1, 0.2, 0.4, 0.6, 1.0)
WIDTHS = {5: (5.8, 8.6, 12.4, 15.2, 19.6), 6: (1.2, 2.6, 4.2, 5.2, 6.8)}
PEAKS = {5: (0.6, 0.69, 0.84, 0.94, 1.0), 6: (0.52, 0.57, 0.74, 0.89, 1.0)}
THRESHOLD = 0.51


def fidelity(figure, epsilon, omega):
    a = (1 + epsilon) ** 2 + omega**2
    if figure == 5:
        return 1 / (2 - 4 * epsilon / a)
    b = (1 - epsilon) ** 2 + omega**2
    return 1 / (1 + 2 * a * b / (a * a + b * b))


def peak(figure, epsilon):
    return fidelity(figure, epsilon, 0.0)


def bandwidth(figure, epsilon):
    if peak(figure, epsilon) < THRESHOLD:
        return 0.0
    lo, hi = 0.0, 1.0
    while fidelity(figure, epsilon, hi) >= THRESHOLD:
        hi *= 2
    for _ in range(100):
        mid = (lo + hi) / 2
        if fidelity(figure, epsilon, mid) >= THRESHOLD:
            lo = mid
        else:
            hi = mid
    return lo + hi


def inverse(function, target):
    lo, hi = 0.0, 1.0
    if target <= function(lo):
        return 0.0
    if target >= function(hi):
        return 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if function(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def tolerance(metric, printed):
    if metric == "peak" and printed == 1.0:
        return 1e-9  # exact unit fidelity, per the original protocol
    return 0.05 if metric == "bandwidth" or printed == 0.6 else 0.005


def interval(figure, metric, printed):
    half = tolerance(metric, printed)
    fn = (
        (lambda e: bandwidth(figure, e))
        if metric == "bandwidth"
        else (lambda e: peak(figure, e))
    )
    return [inverse(fn, max(0, printed - half)), inverse(fn, printed + half)]


def intersect(intervals):
    lo, hi = max(x[0] for x in intervals), min(x[1] for x in intervals)
    return [lo, hi] if lo <= hi else None


def run():
    rows, groups = [], []
    for i, epsilon in enumerate(EPSILONS):
        constraints = []
        for fig in (5, 6):
            for metric, values in (("bandwidth", WIDTHS[fig]), ("peak", PEAKS[fig])):
                printed = values[i]
                calculated = (
                    bandwidth(fig, epsilon)
                    if metric == "bandwidth"
                    else peak(fig, epsilon)
                )
                tol = tolerance(metric, printed)
                item = {
                    "key": f"fig{fig}_{metric}",
                    "figure": fig,
                    "metric": metric,
                    "printed": printed,
                    "rounding_interval": [
                        round(printed - tol, 10),
                        round(printed + tol, 10),
                    ],
                    "epsilon_interval": interval(fig, metric, printed),
                    "at_nominal_epsilon": calculated,
                    "delta_at_nominal": calculated - printed,
                    "old_tolerance": tol,
                    "old_pass": abs(calculated - printed) <= tol,
                }
                constraints.append(item)
                rows.append({"pump_index": i + 1, "nominal_epsilon": epsilon, **item})
        common = intersect([x["epsilon_interval"] for x in constraints])
        conflicts = [
            {"left": a["key"], "right": b["key"]}
            for j, a in enumerate(constraints)
            for b in constraints[j + 1 :]
            if intersect([a["epsilon_interval"], b["epsilon_interval"]]) is None
        ]
        groups.append(
            {
                "nominal_epsilon": epsilon,
                "constraints": constraints,
                "common_epsilon_interval": common,
                "common_pump_exists": common is not None,
                "pairwise_conflicts": conflicts,
            }
        )
    metrics = {
        "source": "van Loock, Braunstein & Kimble, Phys. Rev. A 62, 022309 (2000), Figs. 5-6",
        "conditions": {
            "threshold_fidelity": THRESHOLD,
            "frequency": "continuous",
            "bandwidth": "two-sided full width 2*omega_star",
            "pump_domain": "0 < epsilon <= 1",
            "fig5": "lossless direct: F=1/[2-4e/((1+e)^2+w^2)]",
            "fig6": "lossless swapping: F=1/[1+2AB/(A^2+B^2)]",
            "A": "(1+e)^2+w^2",
            "B": "(1-e)^2+w^2",
            "rounding": "half unit of last printed decimal, inclusive, except exact F=1 within 1e-9",
        },
        "groups": groups,
        "summary": {
            "groups_with_common_pump": sum(g["common_pump_exists"] for g in groups),
            "groups_total": len(groups),
            "old_fixed_pump_checks_passed": sum(r["old_pass"] for r in rows),
            "old_fixed_pump_checks_total": len(rows),
            "experience": "Peak checks may pass at nominal pump while continuous bandwidth checks fail; inversion independently constrains the hidden pump from every printed value.",
            "unresolved": "Common feasibility cannot reveal the authors' actual unrounded pump or rounding procedure.",
        },
    }
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        fields = (
            "pump_index",
            "nominal_epsilon",
            "key",
            "figure",
            "metric",
            "printed",
            "rounding_interval",
            "epsilon_interval",
            "at_nominal_epsilon",
            "delta_at_nominal",
            "old_tolerance",
            "old_pass",
        )
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: json.dumps(row[k], separators=(",", ":"))
                    if isinstance(row[k], (list, dict))
                    else row[k]
                    for k in fields
                }
            )


if __name__ == "__main__":
    main()
