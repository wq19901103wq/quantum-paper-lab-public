"""Test paired Fig. 21 fit-label compatibility for five archived circuits."""

import argparse
import csv
import json
import math
from pathlib import Path
from zen_shared_fit import hull, intersects, x_slice_bounds

ROOT = Path(__file__).resolve().parents[1]
GRID = [10 ** (-3 + 2.5 * i / 19) for i in range(20)]
SOURCES = {
    "nine_all": "results/zen-surface-layouts-20261216/metrics.json",
    "five": "results/zen-five-connectivity-20261212/metrics.json",
    "seven": "results/zen-steane-connectivity-20261213/metrics.json",
}
TARGETS = {
    "nine_all": (3.42, 3.97, 0.005, "9比特全连接"),
    "seven_all": (3.83, 7.23, 0.005, "7比特全连接"),
    "seven_grid": (4.24, 7.48, 0.005, "7比特网格"),
    "five_all": (11.1, 16.3, 0.05, "5比特全连接"),
    "five_grid": (16.1, 21.3, 0.05, "5比特网格"),
}


def _bernstein(coefficients, p):
    n = len(coefficients) - 1
    return math.fsum(v * p**k * (1 - p) ** (n - k) for k, v in enumerate(coefficients))


def load_points():
    archives = {
        name: json.loads((ROOT / path).read_text(encoding="utf-8"))
        for name, path in SOURCES.items()
    }
    points = {}
    # Use the archived exact path counts for the nine-qubit full-connectivity layout.
    paths = archives["nine_all"]["all"]["fault_paths"]
    accepted, failed = paths["accepted_k"], paths["accepted_failed_k"]
    normalizer = accepted[0]
    if normalizer <= 0:
        raise ValueError("invalid nine-qubit acceptance normalization")
    points["nine_all"] = []
    for index, p in enumerate(GRID):
        mass = _bernstein(accepted, p)
        qmass = _bernstein(failed, p)
        a, q = mass / normalizer, qmass / mass
        points["nine_all"].append(_point(index, p, a, q))
    for code in ("five", "seven"):
        for layout in ("all", "grid"):
            records = archives[code][layout]["points"]
            if len(records) != 20:
                raise ValueError(f"{code}/{layout}: expected 20 archived points")
            key = code + "_" + layout
            points[key] = []
            for i, row in enumerate(records):
                p = row["p"]
                a = row["acceptance"]["exact"]
                q = row["conditional_error"]["exact"]
                if not math.isclose(p, GRID[i], rel_tol=1e-12):
                    raise ValueError(f"{key}: archived p grid mismatch")
                points[key].append(_point(i, p, a, q))
    if set(points) != set(TARGETS):
        raise ValueError("expected exactly the five uncovered circuits")
    return points


def _point(index, p, a, q):
    if not (0 < a <= 1 and q > 0):
        raise ValueError("invalid archived probability")
    return {
        "index": index,
        "p": p,
        "A": a,
        "Q": q,
        "x": -math.log(a) / p,
        "y_raw": q / p**2,
        "y_log": math.log(q / p**2),
    }


def analyze(points):
    result = {}
    for key, rows in points.items():
        target_a, target_c, tol, label = TARGETS[key]
        xbox = (target_a - tol, target_a + tol)
        cbox = (target_c - tol, target_c + tol)
        output = {
            "label": label,
            "points": rows,
            "target": [target_a, target_c],
            "tolerance": tol,
            "acceptance_interval": list(xbox),
        }
        for scale, ykey, cinterval in (
            ("raw", "y_raw", cbox),
            ("log", "y_log", (math.log(cbox[0]), math.log(cbox[1]))),
        ):
            poly = hull([(r["x"], r[ykey]) for r in rows])
            ys = x_slice_bounds(poly, xbox)
            hit = intersects(poly, (xbox, cinterval))
            value_range = (
                None
                if ys is None
                else (ys if scale == "raw" else [math.exp(ys[0]), math.exp(ys[1])])
            )
            output[scale] = {
                "hull_vertices": len(poly),
                "hull": poly,
                "acceptance_reachable": ys is not None,
                "coefficient_range_at_acceptance": value_range,
                "delta_range": None
                if value_range is None
                else [value_range[0] - target_c, value_range[1] - target_c],
                "rounding_box_intersects": hit,
                "judgment": (
                    "相交，可由共同非负权重解释"
                    if hit
                    else "接受指数舍入区间不可达"
                    if ys is None
                    else "接受指数可达，但系数区间与图例舍入范围不相交"
                ),
                "coefficient_rounding_interval": list(cinterval),
            }
        result[key] = output
    return result


def run():
    points = load_points()
    return {
        "paper_reproduced": False,
        "scope": "Archived-point shared nonnegative-weight compatibility for the five Fig. 21 circuits not covered by zen_shared_fit.",
        "paper": "Zen et al., PRX 15, 041012 (2025), Fig. 21, p. 31; author code commit 849341f5d7cf9051a721f5beb3bb4a6618e43e2a.",
        "coordinates": {"raw": ["-ln(A)/p", "Q/p^2"], "log": ["-ln(A)/p", "ln(Q/p^2)"]},
        "weights": "same nonnegative weights summing to one for both paired coordinates",
        "sources": SOURCES,
        "results": analyze(points),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = run()
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (output.parent / "comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        fields = [
            "circuit",
            "scale",
            "acceptance_interval",
            "paper_C",
            "coefficient_min",
            "coefficient_max",
            "delta_min",
            "delta_max",
            "acceptance_reachable",
            "intersects",
            "judgment",
        ]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for key, item in result["results"].items():
            for scale in ("raw", "log"):
                part = item[scale]
                bounds, delta = (
                    part["coefficient_range_at_acceptance"],
                    part["delta_range"],
                )
                writer.writerow(
                    {
                        "circuit": key,
                        "scale": scale,
                        "acceptance_interval": json.dumps(item["acceptance_interval"]),
                        "paper_C": item["target"][1],
                        "coefficient_min": None if bounds is None else bounds[0],
                        "coefficient_max": None if bounds is None else bounds[1],
                        "delta_min": None if delta is None else delta[0],
                        "delta_max": None if delta is None else delta[1],
                        "acceptance_reachable": part["acceptance_reachable"],
                        "intersects": part["rounding_box_intersects"],
                        "judgment": part["judgment"],
                    }
                )


if __name__ == "__main__":
    main()
