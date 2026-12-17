"""Compare Fig. 3 even-k dash midpoints with the fixed limited-spline polyline."""
import argparse
import csv
import json
import math
from pathlib import Path
from shor_spline import knot, sample_segment, SAMPLES, HALF_WIDTH, read_csv

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/shor-smolin-20261217"
KS = (2, 4, 6)
F_MIN, F_MAX = 0.8095, 0.815


def projection(point, a, b):
    vx, vy = b[0]-a[0], b[1]-a[1]
    denom = vx*vx + vy*vy
    t = 0.0 if denom == 0 else max(0.0, min(1.0, ((point[0]-a[0])*vx+(point[1]-a[1])*vy)/denom))
    q = (a[0]+t*vx, a[1]+t*vy)
    return math.dist(point, q), t, q


def polyline(k, outside=False):
    # Nonpositive yields have no finite logarithmic ordinate; start at the
    # first independently generated positive-yield grid point.
    grid = [knot(k, n) for n in range(8095, 8151)]
    start = next(i for i, knot_data in enumerate(grid) if knot_data[3] > 0)
    # The optional off-chart sentinel tests the solid-line rendering convention.
    # It is never interpreted as the logarithm of a physical yield.
    controls = grid[start - int(outside):]
    if len(controls) < 2:
        raise ValueError("positive-yield grid has fewer than two knots")
    points = [(float(controls[0][0]), float(controls[0][1]))]
    # Use the already adopted limited Catmull–Rom rule, including the first
    # segment with a repeated boundary control and the final endpoint.
    for i in range(len(controls)-1):
        a = controls[max(0, i-1)]
        b, c = controls[i:i+2]
        d = controls[min(i+2, len(controls)-1)]
        samples = sample_segment(a, b, c, d, "limited_half_down")
        points.extend((float(x), float(y)) for _, (x, y) in samples)
    return points


def analyze(line, targets):
    # A repeated vertex adds no new projections. Keep original segment numbers.
    spans = [(j, a, b) for j, (a, b) in enumerate(zip(line, line[1:])) if a != b]
    previous, cursor = -1, 0
    for point in targets:
        (distance, t, q), j = min(((projection(point, a, b), j) for j, a, b in spans),
                                  key=lambda v: (v[0][0], v[1]))
        position = j+t
        reversed_order = position < previous
        previous = position
        witness = None
        if distance <= HALF_WIDTH:
            # Exhibit strictly increasing positions within the closed radius. If all
            # independent hits fit, this also certifies maximum ordered coverage.
            for idx, a, b in spans:
                if idx + 1 < cursor:
                    continue
                dist, _, _ = projection(point, a, b)
                if dist > HALF_WIDTH:
                    continue
                vx, vy = b[0]-a[0], b[1]-a[1]
                x, y = point[0]-a[0], point[1]-a[1]
                length2 = vx*vx + vy*vy
                center = (vx*x+vy*y)/length2
                radius = math.sqrt(max(0, HALF_WIDTH**2*length2 - (vx*y-vy*x)**2))/length2
                step = max(0, center-radius, cursor-idx)
                if step <= min(1, center+radius):
                    # Move just inside the interval to limit rounding at the boundary.
                    upper = min(1.0, center+radius)
                    witness = idx + min(upper, step+1e-7)
                    cursor = witness+1e-4
                    break
            if witness is None:
                raise ValueError("independent hits need a separate ordered match")
        yield distance, t, q, j, reversed_order, witness


def compare():
    observed = read_csv(ARCHIVE / "figure-points.csv")
    old = read_csv(ARCHIVE / "figure.csv")
    old_by_key = {(int(r["k"]), float(r["x"]), float(r["y"])): r for r in old}
    if len(old_by_key) != len(old) or len(old) != 832 or sum(r["within"]=="True" for r in old)!=609:
        raise ValueError("changed same-x comparison")
    output = []
    for k in KS:
        targets = [(float(r["x"]), float(r["y"])) for r in observed if int(r["k"]) == k]
        if len(targets) != {2: 126, 4: 143, 6: 140}[k]:
            raise ValueError("unexpected archived midpoint count")
        primary = analyze(polyline(k), targets)
        alternate = analyze(polyline(k, outside=True), targets)
        for index, (point, main, alt) in enumerate(zip(targets, primary, alternate, strict=True), 1):
            distance, t, q, j, reversal, witness = main
            prior = old_by_key[(k, *point)]
            output.append({
                "k": k, "point_index": index, "x": point[0], "y": point[1],
                "paper_rate": float(prior["paper"]), "model_rate": float(prior["local"]),
                "rate_delta_model_minus_paper": float(prior["delta"]),
                "prior_same_x_pass": prior["within"] == "True",
                "segment_index": j, "projection_t": t, "projection_x": q[0],
                "projection_y": q[1], "distance_px": distance,
                "within_half_width_2px": distance <= HALF_WIDTH,
                "nearest_reversal": reversal, "ordered_witness": witness,
                "sentinel_distance": alt[0], "sentinel_ordered_witness": alt[-1],
            })
    counts = {}
    for k in KS:
        rs = [r for r in output if r["k"] == k]
        counts[str(k)] = {
            "points": len(rs),
            "nearest_reversals": sum(r["nearest_reversal"] for r in rs),
            "ordered_hits": sum(r["ordered_witness"] is not None for r in rs),
            "sentinel_hits": sum(r["sentinel_ordered_witness"] is not None for r in rs),
            "sentinel_max_distance": max(r["sentinel_distance"] for r in rs),
            "within_2px": sum(r["within_half_width_2px"] for r in rs),
            "outside_2px": sum(not r["within_half_width_2px"] for r in rs),
            "prior_same_x_pass": sum(r["prior_same_x_pass"] for r in rs),
            "prior_same_x_fail": sum(not r["prior_same_x_pass"] for r in rs),
            "both_pass": sum(r["within_half_width_2px"] and r["prior_same_x_pass"] for r in rs),
            "geometry_only_pass": sum(r["within_half_width_2px"] and not r["prior_same_x_pass"] for r in rs),
            "both_fail": sum(not r["within_half_width_2px"] and not r["prior_same_x_pass"] for r in rs),
        }
    return {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Fig. 3, PDF p.13",
        "scope": "even-k dashed midpoint geometry, k=2,4,6; not a change to the 609/832 main comparison",
        "grid": {"f_start": F_MIN, "f_end": F_MAX, "step": 0.0001, "samples_per_segment": SAMPLES, "limiter_source": "existing shor_spline.py"},
        "distance": "Euclidean distance in original EPS coordinates to nearest segment projection on the ordered limited-spline polyline; endpoints included; half-width radius 2 EPS units",
        "counts": counts, "total_points": len(output),
        "prior_main_comparison": {"passed": 609, "total": 832, "changed": False},
        "records": output,
        "limitations": [
            "The sentinel (y=19087) is observed on solid paths only. It is an alternative rendering hypothesis.",
            "Dashed stroke centers are image measurements, not author control points. The shared grid is fixed; no per-point parameter changes or translation.",
            "The uniform source grid and model yields are reused. The original author workbook and exact dash sampling parameters are unavailable.",
            "The prior same-x verdict is preserved separately and is not reclassified by this geometric diagnostic."
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = compare()
    rows = result.pop("records")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
