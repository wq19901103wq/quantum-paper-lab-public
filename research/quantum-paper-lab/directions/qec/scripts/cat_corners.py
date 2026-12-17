"""Joint corner-rounding, cap-length and residual diagnostic for Fig. 8."""
import argparse
import csv
import json
import math
from pathlib import Path

from cat_caps import calculate as cap_scan

HALF_WIDTH = 2.0
ROUNDING_RADIUS = math.sqrt(0.5)
MIDPOINT_LENGTH_ERROR = math.sqrt(2.0)


def corner_width_bound(corners):
    """Upper bound for a rounded observed side, with each corner within .5/axis."""
    a, b = corners
    dx, dy = abs(a[0]-b[0]), abs(a[1]-b[1])
    return math.hypot(dx + 1.0, dy + 1.0)


def classify_length(length):
    low = max(0.0, length - MIDPOINT_LENGTH_ERROR)
    high = length + MIDPOINT_LENGTH_ERROR
    if low >= 2*HALF_WIDTH:
        status = "guaranteed_ge4"
    elif high >= 2*HALF_WIDTH:
        status = "possible_ge4"
    else:
        status = "impossible_ge4"
    return low, high, status


def calculate():
    base_metrics, point_rows = cap_scan()
    grouped = {}
    for r in point_rows:
        if r["style"] == "dashed":
            grouped.setdefault((r["p"],r["line"]), []).append(r)
    records = []
    for (p,line), ends in sorted(grouped.items()):
        if len(ends) != 2:
            continue
        pair = [(r["x"], r["y"]) for r in ends]
        length = math.dist(*pair)
        lo, hi, length_status = classify_length(length)
        # For short observed segments the protocol retains both raw points.
        # Their distance intervals cannot exclude a different retracted path.
        valid = length >= 2*HALF_WIDTH
        low = max(r["conditional_lower_ps"] for r in ends)
        high = max(r["conditional_upper_ps"] for r in ends)
        records.append(dict(
            p=p, line=line, length=length, length_lower=lo, length_upper=hi,
            length_status=length_status, residual_lower_max=low, residual_upper_max=high,
            joint_possible=length_status!="impossible_ge4" and (not valid or low<=HALF_WIDTH),
            joint_guaranteed=length_status=="guaranteed_ge4" and high<=HALF_WIDTH))
    if len(point_rows) != 1259 or len(records) != 416:
        raise ValueError(f"population changed: {len(point_rows)} points, {len(records)} paired strokes")
    categories = {}
    for status in ("guaranteed_ge4", "possible_ge4", "impossible_ge4"):
        subset = [r for r in records if r["length_status"] == status]
        categories[status] = dict(count=len(subset),
                                  joint_possible=sum(r["joint_possible"] for r in subset),
                                  joint_guaranteed=sum(r["joint_guaranteed"] for r in subset))
    # Source row 2363. AB and CD are the axial edges. Even a
    # transposed rectangle needs both dimensions to be at least 4.
    corners = [(861,1455), (862,1454), (867,1455), (866,1456)]
    edge_bounds = [corner_width_bound((corners[0], corners[1])),
                   corner_width_bound((corners[2], corners[3]))]
    a,b,c,d = corners
    midpoints = {tuple((x+y)/2 for x,y in zip(u,v)) for u,v in [(a,d),(b,c)]}
    if midpoints != {(r["x"],r["y"]) for r in grouped[4,2363]}:
        raise ValueError("corners disagree with the archived axis")
    corner_result = dict(line=2363, corners=corners,
                         observed_axial_vectors=[[1,-1],[-1,1]],
                         maximum_true_axial_lengths=edge_bounds,
                         required_half_width=2.0, minimum_length=4.0,
                         strict_gap=4.0-max(edge_bounds),
                         nearest_integer_coordinate_error=0.5,
                         orthogonal_rectangle_feasible=all(x >= 4.0 for x in edge_bounds),
                         conclusion="impossible: each axial edge is at most 2*sqrt(2) < 4")
    by_p = {}
    for p in (2, 4, 6):
        subset = [r for r in records if r["p"] == p]
        by_p[str(p)] = {
            "paired_segments": len(subset),
            "length": {s: sum(r["length_status"] == s for r in subset)
                       for s in ("guaranteed_ge4","possible_ge4","impossible_ge4")},
            "joint_possible": sum(r["joint_possible"] for r in subset),
            "joint_guaranteed": sum(r["joint_guaranteed"] for r in subset),
            "joint_impossible": sum(not r["joint_possible"] for r in subset),
            "counterexamples": [
                {"line": r["line"], "length": r["length"],
                 "length_interval": [r["length_lower"],r["length_upper"]],
                 "length_status": r["length_status"],
                 "max_residual_interval": [r["residual_lower_max"],r["residual_upper_max"]],
                 "joint_possible": r["joint_possible"]}
                for r in subset if not r["joint_possible"]]
        }
    summary = dict(paper="quant-ph/9706061v3", figure=8,
                   diagnostic_only=True, half_width=HALF_WIDTH,
                   required_axis_length=4.0,
                   full_population_points=len(point_rows),
                   solid_points=base_metrics["by_style"]["solid"]["after"]["count"],
                   dashed_points=base_metrics["by_style"]["dashed"]["after"]["count"],
                   primary_reference=dict(
                       continuous_outside=base_metrics["overall"]["continuous"]["outside"],
                       bezier_outside=base_metrics["overall"]["before"]["outside"],
                       tolerance_ps=HALF_WIDTH),
                   rounding_model="each original corner coordinate within 0.5 of registered integer",
                   midpoint_axis_length_error_ps=MIDPOINT_LENGTH_ERROR,
                   rounding_radius_ps=ROUNDING_RADIUS,
                   length_categories=categories, by_curve=by_p,
                   corner_2363=corner_result,
                   joint_possible_total=sum(r["joint_possible"] for r in records),
                   joint_guaranteed_total=sum(r["joint_guaranteed"] for r in records),
                   joint_impossible_total=sum(not r["joint_possible"] for r in records),
                   interpretation="possible means interval constraints do not exclude; it is not a constructed common rectangle/path",
                   source="arXiv v3 Fig. 8; registered vertices.csv and prior complete scan",
                   )
    # compact archival CSV: one row per curve/status plus only joint counterexamples
    csv_rows = []
    for p in (2, 4, 6):
        for status in ("guaranteed_ge4","possible_ge4","impossible_ge4"):
            subset = [r for r in records if r["p"] == p and r["length_status"] == status]
            csv_rows.append(dict(row_type="group", p=p, line="", length_status=status,
                count=len(subset), joint_possible=sum(r["joint_possible"] for r in subset),
                joint_guaranteed=sum(r["joint_guaranteed"] for r in subset),
                length_min=min((r["length"] for r in subset), default=""),
                length_max=max((r["length"] for r in subset), default=""),
                counterexample=""))
        for r in records:
            if r["p"] == p and not r["joint_possible"]:
                csv_rows.append(dict(row_type="counterexample", p=p, line=r["line"],
                    length_status=r["length_status"], count=1,
                    joint_possible=False, joint_guaranteed=False,
                    length_min=r["length"], length_max=r["length"],
                    counterexample=json.dumps({
                        "length_interval":[r["length_lower"],r["length_upper"]],
                        "residual_interval":[r["residual_lower_max"],r["residual_upper_max"]]},
                        separators=(",",":"))))
    return summary, csv_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
