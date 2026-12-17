"""Geometric line-width diagnostic for the Birnbaum zz transmission peaks."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HALF_WIDTH_PDF = 4.17899 / 2
if __package__:
    from .read_birnbaum_figures import AXES
else:
    from read_birnbaum_figures import AXES

_, X_SCALE, _, _, _, Y_SCALE = AXES[2]
T_LIMIT = HALF_WIDTH_PDF / Y_SCALE


def project(point, a, b):
    """Return Euclidean distance, projected x and segment fraction."""
    px, py = point
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    fraction = (
        0.0 if den == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / den))
    )
    qx, qy = ax + fraction * dx, ay + fraction * dy
    return math.hypot(px - qx, py - qy), qx, fraction


def nearest(point, curve):
    """Project to a piecewise-linear curve; preserve which end was clipped."""
    curve = sorted(curve)
    if len(curve) < 2:
        raise ValueError("curve needs at least two points")
    best = None
    for i, (a, b) in enumerate(zip(curve, curve[1:])):
        d, qx, f = project(
            point, (X_SCALE * a[0], Y_SCALE * a[1]), (X_SCALE * b[0], Y_SCALE * b[1])
        )
        row = (d, qx / X_SCALE, i, f)
        if best is None or row[0] < best[0]:
            best = row
    d, x, i, f = best
    clipped = (i == 0 and f == 0.0) or (i == len(curve) - 2 and f == 1.0)
    return d, x, clipped


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def diagnose(points, curve):
    rows = []
    for p in points:
        x, paper = float(p["x"]), float(p["paper"])
        d, near_x, clipped = nearest(
            (X_SCALE * x, Y_SCALE * paper), [pt for pt in curve if x * pt[0] > 0]
        )
        delta = float(p["computed"]) - paper
        rows.append(
            {
                "x": x,
                "paper_T": paper,
                "computed_T": float(p["computed"]),
                "vertical_delta_T": delta,
                "nearest_x": near_x,
                "distance_pdf": d,
                "vertical_pass": abs(delta) <= T_LIMIT,
                "normal_pass": d <= HALF_WIDTH_PDF,
                "endpoint_clipped": clipped,
            }
        )
    return rows


def summary(rows):
    ds = [r["distance_pdf"] for r in rows]
    v = [r["vertical_pass"] for r in rows]
    n = [r["normal_pass"] for r in rows]
    clip = [r["endpoint_clipped"] for r in rows]
    worst = max(rows, key=lambda r: r["distance_pdf"])
    ordered = sorted(ds)
    median = (
        (ordered[len(ds) // 2 - 1] + ordered[len(ds) // 2]) / 2
        if len(ds) % 2 == 0
        else ordered[len(ds) // 2]
    )
    return {
        "points": len(rows),
        "vertical_pass": sum(v),
        "normal_pass": sum(n),
        "endpoint_clipped": sum(clip),
        "median_distance_pdf": median,
        "max_distance_pdf": max(ds),
        "worst": worst,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    base = ROOT / "results"
    reference = [
        r
        for r in read_csv(base / "birnbaum-zz-20261215/reference.csv")
        if r["quantity"] == "T" and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    original_rows = [
        r
        for r in read_csv(base / "birnbaum-grid-20261217/comparison.csv")
        if r["quantity"] == "T"
        and r["step"] == "0"
        and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    dense_rows = [
        r
        for r in read_csv(base / "birnbaum-grid-20261217/comparison.csv")
        if r["quantity"] == "T"
        and r["step"] == "0.001"
        and 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    peak_states = [
        r
        for r in read_csv(base / "birnbaum-grid-20261217/peaks.csv")
        if 0.97 <= abs(float(r["x"])) <= 1.03
    ]
    dense_nodes = {float(r["node"]) for r in dense_rows}
    peak_states = [r for r in peak_states if float(r["x"]) in dense_nodes]
    if len(peak_states) != len(dense_nodes):
        raise ValueError("missing or duplicated grid nodes")
    curves = {
        "original_coordinates": [
            (float(r["x"]), float(r["n4_transmission"]))
            for r in read_csv(base / "birnbaum-zz-20261215/states.csv")
            if 0.97 <= abs(float(r["x"])) <= 1.03
        ],
        "dense_0.001": [
            (float(r["x"]), float(r["n4_transmission"])) for r in peak_states
        ],
    }
    results = {}
    all_rows = []
    for key, data in (
        ("original_coordinates", original_rows),
        ("dense_0.001", dense_rows),
    ):
        if len(data) != 72 or len(reference) != 72:
            raise ValueError(
                f"expected 72 peak vertices; got reference={len(reference)}, {key}={len(data)}"
            )
        if any(
            tuple(row[k] for k in ("x", "paper", "index"))
            != tuple(ref[k] for k in ("x", "paper", "index"))
            for ref, row in zip(reference, data)
        ):
            raise ValueError("figure points differ")
        points = [
            {"x": ref["x"], "paper": ref["paper"], "computed": row["computed"]}
            for ref, row in zip(reference, data)
        ]
        diagnosed = diagnose(points, curves[key])
        for row in diagnosed:
            row["curve"] = key
            all_rows.append(row)
        results[key] = summary(diagnosed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(
            {
                "figure": "Nature 436 (2005) Supplement Fig. 1 black zz T",
                "pdf_coordinate_scales": {
                    "x_per_detuning": X_SCALE,
                    "y_per_T": Y_SCALE,
                },
                "vertical_half_width_T": T_LIMIT,
                "normal_half_width_pdf": HALF_WIDTH_PDF,
                "original_judgment_unchanged": True,
                "curves": results,
            },
            stream,
            ensure_ascii=False,
            indent=2,
        )
        stream.write("\n")
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        fields = [
            "curve",
            "x",
            "paper_T",
            "computed_T",
            "vertical_delta_T",
            "nearest_x",
            "distance_pdf",
            "vertical_pass",
            "normal_pass",
            "endpoint_clipped",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writerow(
            {
                "curve": "curve",
                "x": "x",
                "paper_T": "paper_T",
                "computed_T": "sim_T",
                "vertical_delta_T": "delta_T",
                "nearest_x": "near_x",
                "distance_pdf": "dist_pdf",
                "vertical_pass": "vert_ok",
                "normal_pass": "normal_ok",
                "endpoint_clipped": "clipped",
            }
        )
        for row in all_rows:
            writer.writerow(
                {
                    "curve": "orig"
                    if row["curve"] == "original_coordinates"
                    else "dense",
                    "x": f"{row['x']:.6f}",
                    "paper_T": f"{row['paper_T']:.9f}",
                    "computed_T": f"{row['computed_T']:.9f}",
                    "vertical_delta_T": f"{row['vertical_delta_T']:.9f}",
                    "nearest_x": f"{row['nearest_x']:.6f}",
                    "distance_pdf": f"{row['distance_pdf']:.6f}",
                    "vertical_pass": int(row["vertical_pass"]),
                    "normal_pass": int(row["normal_pass"]),
                    "endpoint_clipped": int(row["endpoint_clipped"]),
                }
            )


if __name__ == "__main__":
    main()
