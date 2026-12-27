#!/usr/bin/env python3
"""One shared normalization test for Douglas et al. Fig. 3(b) theory lines."""
import argparse
import csv
import json
import math
from pathlib import Path

DETUNINGS_GHZ = (400, 800, 1300, 2800)
EDGE_GHZ = 333000.0
ALPHA = 10.6
CELL_GHZ = 12.2
LINEWIDTH_MHZ = 4.56
TOLERANCE = 0.012
DEFAULT_VERTICES = (Path(__file__).resolve().parents[1]
                    / "results/induced-cavity-20261226/vertices.csv")


def analytic(r_over_a, detuning_ghz, linewidth_mhz=LINEWIDTH_MHZ):
    """Eq. (4) at equivalent lattice sites; frequencies are divided by 2 pi."""
    length = math.sqrt(ALPHA * EDGE_GHZ / detuning_ghz) / math.pi
    return (CELL_GHZ**2 / (2 * detuning_ghz * length * linewidth_mhz * 1e-3)
            * math.exp(-r_over_a / length))


def read_main_lines(path):
    groups = {d: [] for d in DETUNINGS_GHZ}
    with Path(path).open(newline="") as stream:
        for row in csv.DictReader(stream):
            tag = row["series"]
            if tag.startswith("3b_line_"):
                detuning = int(tag.removeprefix("3b_line_"))
                if detuning in groups:
                    groups[detuning].append((float(row["x"]), float(row["paper"])))
    if any(not rows for rows in groups.values()):
        raise ValueError("vertices file must contain all four 3b_line_<GHz> series")
    return groups


def compare(groups, tolerance=TOLERANCE):
    points = [(detuning, x, paper, analytic(x, detuning))
              for detuning in DETUNINGS_GHZ for x, paper in groups[detuning]]
    if len(points) != 380:
        raise ValueError(f"expected 380 Fig. 3 main-line vertices, found {len(points)}")
    scale = sum(m * y for _, _, y, m in points) / sum(m * m for _, _, y, m in points)
    intervals, bands = {}, {}
    for detuning in DETUNINGS_GHZ:
        rows = [p for p in points if p[0] == detuning]
        low = max(max(0.0, (y - tolerance) / m) for _, _, y, m in rows)
        high = min((y + tolerance) / m for _, _, y, m in rows)
        intervals[detuning] = (low, high)
        at_fit = [scale * m - y for _, _, y, m in rows]
        at_unscaled = [m - y for _, _, y, m in rows]
        bands[str(detuning)] = {
            "points": len(rows),
            "within_tolerance_at_unscaled_model": sum(abs(e) <= tolerance for e in at_unscaled),
            "within_tolerance_at_global_least_squares_scale": sum(abs(e) <= tolerance for e in at_fit),
            "scale_interval_for_all_vertices": [low, high] if low <= high else None,
            "rms_abs_difference_at_global_scale": math.sqrt(sum(e*e for e in at_fit)/len(rows)),
            "max_abs_difference_at_global_scale": max(map(abs, at_fit)),
        }
    common_low = max(v[0] for v in intervals.values())
    common_high = min(v[1] for v in intervals.values())
    witness = (common_low + common_high) / 2 if common_low <= common_high else None
    witness_errors = [witness * m - y for _, _, y, m in points] if witness is not None else []
    fit_errors = [scale * m - y for _, _, y, m in points]
    return {
        "vertices": len(points),
        "linewidth_MHz": LINEWIDTH_MHZ,
        "tolerance_absolute": tolerance,
        "global_least_squares_scale": scale,
        "global_within_tolerance_at_least_squares_scale": sum(abs(e) <= tolerance for e in fit_errors),
        "global_rms_abs_difference_at_least_squares_scale": math.sqrt(sum(e*e for e in fit_errors)/len(points)),
        "global_max_abs_difference_at_least_squares_scale": max(map(abs, fit_errors)),
        "common_scale_interval_for_all_vertices": (
            [common_low, common_high] if common_low <= common_high else None),
        "common_interval_witness_scale": witness,
        "global_within_tolerance_at_witness_scale": (
            sum(abs(e) <= tolerance for e in witness_errors) if witness is not None else 0),
        "global_max_abs_difference_at_witness_scale": (
            max(map(abs, witness_errors)) if witness_errors else None),
        "bands": bands,
        "interpretation": "The unscaled model is the fixed absolute prediction. The shared-scale "
                          "interval tests whether one common normalization can cover every vertex; "
                          "the fitted and witness scales are diagnostics, not independent FDTD.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vertices", type=Path, default=DEFAULT_VERTICES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(read_main_lines(args.vertices))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
