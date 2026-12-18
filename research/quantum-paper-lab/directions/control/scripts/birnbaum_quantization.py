"""Quantify detuning shifts needed by the fixed Fig. 1 peak criterion."""

import argparse
import csv
import json
import math
from statistics import median
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REF = BASE / "results/birnbaum-zz-20261215/reference.csv"
PEAKS = BASE / "results/birnbaum-grid-20261217/peaks.csv"
STATES = BASE / "results/birnbaum-zz-20261215/states.csv"
TOL = 4.17899 / (2 * 5302.13)
GTOL = 4.17899 / (2 * 35.001)


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def allowed(curve, y, tol):
    """All x intervals on a piecewise linear curve satisfying |f(x)-y|<=tol."""
    result = []
    lo, hi = y - tol, y + tol
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if max(y0, y1) < lo or min(y0, y1) > hi:
            continue
        if y0 == y1:
            a, b = (x0, x1) if lo <= y0 <= hi else (x0, x0)
        else:
            xa = x0 + (lo - y0) * (x1 - x0) / (y1 - y0)
            xb = x0 + (hi - y0) * (x1 - x0) / (y1 - y0)
            a, b = max(x0, min(xa, xb)), min(x1, max(xa, xb))
        if a <= b:
            result.append([a, b])
    merged = []
    for a, b in sorted(result):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def ordered_witness(points):
    """Greedily choose the least feasible x' in nondecreasing input-x order."""
    previous = -math.inf
    chosen = []
    for point in sorted(points, key=lambda p: (p[0], p[1])):
        x, intervals = point
        lower = math.nextafter(previous, math.inf)
        candidates = [max(a, lower) for a, b in intervals if max(a, lower) <= b]
        if not candidates:
            return None
        value = min(candidates)
        chosen.append((x, value))
        previous = value
    return chosen


def intersect_unions(first, second):
    pieces = [
        [max(a, c), min(b, d)]
        for a, b in first
        for c, d in second
        if max(a, c) <= min(b, d)
    ]
    merged = []
    for a, b in sorted(pieces):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def nearest(x, intervals):
    if not intervals:
        return None, None
    best = min((min(max(x, a), b) for a, b in intervals), key=lambda v: (abs(v - x), v))
    return best, best - x


def calculate():
    ref = read(REF)
    peak_rows = read(PEAKS)
    states = read(STATES)
    fine = {float(r["x"]): float(r["n4_transmission"]) for r in peak_rows}
    peak_curve = sorted((x, y) for x, y in fine.items() if 0.97 <= abs(x) <= 1.03)
    # Keep the two physical peaks separate; no connection is drawn through the gap.
    curves = {
        "left": [(x, y) for x, y in peak_curve if x < 0],
        "right": [(x, y) for x, y in peak_curve if x > 0],
    }
    targets = [
        r for r in ref if r["quantity"] == "T" and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    if len(targets) != 72:
        raise ValueError(f"expected 72 peak vertices, found {len(targets)}")
    rows, constraints = [], []
    for r in targets:
        x, y = float(r["x"]), float(r["paper"])
        side = "left" if x < 0 else "right"
        iv = allowed(curves[side], y, TOL)
        xnear, dx = nearest(x, iv)
        rows.append(
            {
                "index": r["index"],
                "side": side,
                "x_original": x,
                "paper_T": y,
                "x_nearest_feasible": xnear,
                "minimum_signed_shift": dx,
                "minimum_absolute_shift": abs(dx) if dx is not None else None,
                "interval_count": len(iv),
                "feasible_x_intervals": json.dumps(iv, separators=(",", ":")),
            }
        )
        constraints.append((x, iv))

    ordered_peak = ordered_witness(constraints)
    # Association values are also constrained at their original x positions.
    # Verify all 386 source vertices on the same archived, full-range state curve.
    gcurve = sorted((float(r["x"]), math.log10(float(r["n4_g2"]))) for r in states)
    assoc = [r for r in ref if r["quantity"] == "log10_g2"]
    if len(assoc) != 386:
        raise ValueError(f"expected 386 association vertices, found {len(assoc)}")
    assoc_points = []
    for r in assoc:
        x, y = float(r["x"]), float(r["paper"])
        assoc_points.append((x, allowed(gcurve, y, GTOL)))
    ordered_assoc = ordered_witness(assoc_points)
    # A common monotone coordinate remapping must satisfy both plotted series.
    # At duplicate x coordinates, intersect both series' admissible sets first.
    combined = {}
    for x, iv in constraints + assoc_points:
        if x in combined:
            combined[x] = intersect_unions(combined[x], iv)
        else:
            combined[x] = iv
    ordered_all = ordered_witness([(x, iv) for x, iv in combined.items()])

    # A witness at the worst per-point lower bound proves a simultaneous
    # minimax shift, including the association constraints.
    radius = max(r["minimum_absolute_shift"] for r in rows)
    bounded = ordered_witness(
        [
            (x, intersect_unions(iv, [[x - radius, x + radius]]))
            for x, iv in combined.items()
        ]
    )

    # Compare with the original solved state at the exact plotted x.
    archived = {float(r["x"]): float(r["n4_transmission"]) for r in states}
    for row in rows:
        row["original_delta"] = archived[row["x_original"]] - row["paper_T"]
    failed = sum(abs(row["original_delta"]) > TOL for row in rows)
    # Source records confirm vector-axis calibration, not the author's acquisition
    # or plotting quantizer. Consequently no rounding interval is presumed here.
    shifts = [
        r["minimum_absolute_shift"]
        for r in rows
        if r["minimum_absolute_shift"] is not None
    ]
    failed_shifts = sorted(
        r["minimum_absolute_shift"]
        for r in rows
        if r["minimum_absolute_shift"] is not None and abs(r["original_delta"]) > TOL
    )
    spacings = sorted(
        b - a
        for a, b in zip(
            sorted(set(float(r["x"]) for r in states)),
            sorted(set(float(r["x"]) for r in states))[1:],
        )
    )
    return {
        "figure": "Nature 436 (2005) Supplement Fig. 1 black zz transmission peaks",
        "criterion": {
            "same_x_vertical_T_tolerance": TOL,
            "association_log10_g2_tolerance": GTOL,
            "recalibration_or_vertical_fit": False,
        },
        "counts": {
            "peak_vertices": len(rows),
            "peak_old_failures": failed,
            "peak_vertices_with_allowed_x": sum(
                bool(json.loads(r["feasible_x_intervals"])) for r in rows
            ),
            "ordered_peak_assignment_exists": ordered_peak is not None,
            "association_vertices": len(assoc),
            "association_ordered_assignment_exists": ordered_assoc is not None,
            "shared_ordered_assignment_exists": ordered_all is not None,
        },
        "required_shift": {
            "all_vertices_min": min(shifts),
            "all_vertices_median": median(shifts),
            "all_vertices_max": max(shifts),
            "failed_vertices_min": min(failed_shifts) if failed_shifts else None,
            "failed_vertices_median": median(failed_shifts) if failed_shifts else None,
            "failed_vertices_minimum_rescue_max": max(failed_shifts)
            if failed_shifts
            else None,
        },
        "sampling_clues": {
            "unique_full_scan_detunings": len(spacings) + 1,
            "full_scan_spacing_min": min(spacings),
            "full_scan_spacing_max": max(spacings),
            "uniform_full_scan_spacing": max(spacings) - min(spacings) < 1e-12,
            "interpretation": "full-scan states share the figure-vertex inputs; nonuniform vertices reveal the published path coordinates, not the hidden acquisition grid. The separately generated peak-node scan is uniform at 0.001.",
        },
        "source_precision": {
            "confirmed_author_grid": None,
            "confirmed_rounding_interval": None,
            "note": "Original supplement PDF vector vertices and tick calibration identify plotted coordinates; no author scan file or plotting source establishes detuning quantization/rounding. Do not infer precision from residuals.",
        },
        "ordered_peak_witness": ordered_peak,
        "minimax_shared_bound": radius if bounded is not None else None,
        "bounded_witness": bounded,
        "ordered_association_witness": ordered_assoc,
        "ordered_shared_coordinate_witness": ordered_all,
        "scope": "Piecewise-linear interpolation of archived cutoff-4 states. Peak interval search is restricted to the measured fine-grid support on each side. These are required-coordinate conditions, not a claim that the author's coordinates were quantized this way.",
    }, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with args.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
