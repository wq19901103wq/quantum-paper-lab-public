#!/usr/bin/env python3
"""Aggregate the archived independent Fig. 3 boundary models in inset coordinates."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
INPUTS = {
    "hashing": HERE / "results/fern-hashing-20261217/metrics.json",
    "single": HERE / "results/fern-single-20261217/metrics.json",
    "cascade": HERE / "results/fern-pair-20261217/metrics.json",
}
FIELDS = (
    "curve",
    "direction",
    "fixed",
    "index",
    "eps_x",
    "eps_z",
    "qx",
    "qz",
    "model_value",
    "delta_probability",
    "direct_axis_residual_eps",
    "within_half_width",
    "smooth_dx_eps",
    "smooth_dz_eps",
    "smooth_distance_eps",
    "smooth_rounded",
    "smooth_within_half_width",
)


def load_rows():
    rows = []
    for curve, path in INPUTS.items():
        data = json.loads(path.read_text(encoding="utf-8"))
        records = data["comparisons"]
        if curve == "hashing":
            records = [
                r for r in records if r["version"] == "v3" and r["panel"] == "inds"
            ]
        else:
            records = [r for r in records if r["panel"] == "inds"]
        for r in records:
            if curve == "hashing":
                smooth_dx, smooth_dz = r["bezier_dx_eps"], r["bezier_dz_eps"]
                value, delta = r["local_qz"], r["delta_qz"]
                dist = abs(r["delta_eps"])
                rounded, smooth_within = (
                    r["bezier_rounded"],
                    (smooth_dx * smooth_dx + smooth_dz * smooth_dz <= 2.5 * 2.5),
                )
            else:
                smooth_dx, smooth_dz = r["smooth_dx_eps"], r["smooth_dz_eps"]
                value = r["local"]
                delta = r["local"] - r["paper"]
                dist = (
                    abs(r["axis_difference_eps"])
                    if "axis_difference_eps" in r
                    else abs(delta) / (0.0000075 if r["fixed"] == "qX" else 0.03 / 5600)
                )
                rounded, smooth_within = r["smooth_rounded"], r["smooth_within"]
            rows.append(
                {
                    "curve": curve,
                    "direction": r.get("kind", r.get("inner", "hashing")),
                    "fixed": r.get("fixed", "qX"),
                    "index": r["index"],
                    "eps_x": r["eps_x"],
                    "eps_z": r["eps_z"],
                    "qx": r["qx"],
                    "qz": r.get("qz", r.get("paper_qz")),
                    "model_value": value,
                    "delta_probability": delta,
                    "direct_axis_residual_eps": dist,
                    "within_half_width": r["within"],
                    "smooth_dx_eps": smooth_dx,
                    "smooth_dz_eps": smooth_dz,
                    "smooth_distance_eps": (
                        smooth_dx * smooth_dx + smooth_dz * smooth_dz
                    )
                    ** 0.5,
                    "smooth_rounded": rounded,
                    "smooth_within_half_width": smooth_within,
                }
            )
    if len(rows) != 58:
        raise ValueError(f"expected 58 v3 inset vertices, got {len(rows)}")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    rows = load_rows()
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(
            {
                "paper": "arXiv:0708.1597v3 Fig. 3",
                "source_files": [
                    p.relative_to(HERE).as_posix() for p in INPUTS.values()
                ],
                "inset": {
                    "total": 58,
                    "direct_within": sum(r["within_half_width"] for r in rows),
                    "direct_outside": sum(not r["within_half_width"] for r in rows),
                    "posthoc_smooth_within": sum(
                        r["smooth_within_half_width"] for r in rows
                    ),
                    "posthoc_smooth_rounded": sum(r["smooth_rounded"] for r in rows),
                },
                "curves": {
                    curve: {
                        "total": sum(r["curve"] == curve for r in rows),
                        "direct_within": sum(
                            r["curve"] == curve and r["within_half_width"] for r in rows
                        ),
                        "smooth_within": sum(
                            r["curve"] == curve and r["smooth_within_half_width"]
                            for r in rows
                        ),
                        "smooth_rounded": sum(
                            r["curve"] == curve and r["smooth_rounded"] for r in rows
                        ),
                    }
                    for curve in ("hashing", "single", "cascade")
                },
                "criterion": "point-to-theoretical-curve Euclidean distance in original EPS coordinates <= 2.5",
                "interpretation": "smooth fields are prior curve-specific post-hoc candidates; not evidence of a shared author plotting rule",
                "outlier_smooth_rounded": sum(
                    (not r["within_half_width"]) and r["smooth_rounded"] for r in rows
                ),
                "outlier_smooth_only": sum(
                    (not r["within_half_width"]) and not r["smooth_rounded"]
                    for r in rows
                ),
                "direct_distance_note": "direct_axis_residual_eps is the fixed-axis residual (cascade converted from the independent variable of each branch and archived EPS axis scales); no new nearest-curve distance or calibration covariance was available",
            },
            f,
            indent=2,
        )
        f.write("\n")
    csv_path = out.with_name("comparison.csv")
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
