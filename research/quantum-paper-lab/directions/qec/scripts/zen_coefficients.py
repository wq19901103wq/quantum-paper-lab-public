"""Compare Zen Fig. 9b fit labels with exact low-noise and common-weight curves."""

import argparse
import csv
import json
import math
from pathlib import Path

import zen_curve_classes as zc
import zen_fault_orders as zf
import zen_orders as zo

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/zen-joint-recovery-20261218/metrics.json"
CLASSES = ROOT / "results/zen-curve-classes-20261218/metrics.json"
PAPER21 = ROOT / "references/zen-fig21-surface.json"
PAPER_FITS = {"flag": 2.98, "msmt": 15.1}
FIG21_FITS = {
    "all": {"acceptance_exp_coefficient": 3.42, "error_quadratic_coefficient": 3.97},
    "grid": {"acceptance_exp_coefficient": 8.22, "error_quadratic_coefficient": 2.98},
}
P_GRID = [10 ** (-3 + 2.5 * i / 19) for i in range(20)]


def _low_order(values):
    poly = zc._poly_by_order(tuple(values))
    return next((i for i, value in enumerate(poly) if value), None), poly


def _strict_coefficient(curve):
    accept, fail = curve
    ao, ap = _low_order(accept)
    fo, fp = _low_order(fail)
    if fo != ao + 2:
        raise ValueError(f"expected quadratic conditional error, got orders {ao}, {fo}")
    # p^k(1-p)^(n-k) basis coefficients are not monomial coefficients.
    return fp[fo] / ap[ao]


def _values(curve, pvals):
    accept, fail = curve
    n = len(accept) - 1
    result = []
    for p in pvals:
        weights = zf.weights(p, n)
        a = math.fsum(x * w for x, w in zip(accept, weights))
        q = math.fsum(x * w for x, w in zip(fail, weights)) / a
        result.append(q)
    return result


def _hull(points):
    points = sorted(set(points))
    if len(points) <= 1:
        return points

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _segment_box(a, b, box):
    lo, hi = 0.0, 1.0
    for axis, (mn, mx) in enumerate(box):
        d = b[axis] - a[axis]
        if d == 0:
            if not mn <= a[axis] <= mx:
                return False
            continue
        t0, t1 = (mn - a[axis]) / d, (mx - a[axis]) / d
        lo, hi = max(lo, min(t0, t1)), min(hi, max(t0, t1))
        if lo > hi:
            return False
    return True


def _intersects_box(hull, box):
    if any(
        box[0][0] <= x <= box[0][1] and box[1][0] <= y <= box[1][1] for x, y in hull
    ):
        return True
    if len(hull) == 1:
        return False
    if len(hull) == 2:
        return _segment_box(*hull, box)
    corners = [(x, y) for x in box[0] for y in box[1]]
    if any(
        all(
            (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) >= -1e-15
            for a, b in zip(hull, hull[1:] + hull[:1])
        )
        for c in corners
    ):
        return True
    edges = zip(hull, hull[1:] + hull[:1])
    return any(_segment_box(a, b, box) for a, b in edges)


def _curves_by_class():
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    hits = archive["joint"]["hits"]
    per_class = {row["class"]: row for row in archive["joint"]["per_class"]}
    table = json.loads(
        (ROOT / "references/zen-table1.json").read_text(encoding="utf-8")
    )
    zs = [w for w in table["code_generators"]["Surface-17"] if "Z" in w]
    fig = zc.FIG
    found = {}
    for cls in sorted({row["class"] for row in hits}):
        saved = per_class[cls]
        schedules, count = zo.schedules(
            tuple(map(int, saved["fan10"])),
            tuple(map(int, saved["fan11"])),
            tuple(saved["shared"]),
        )
        if not count:
            raise ValueError(f"class {cls} has no schedule")
        gates = schedules
        # Different accepted recovery tables can yield distinct curves within a gate class.
        for row in (r for r in hits if r["class"] == cls):
            table_id = int(row["table"], 16)
            key = (cls, table_id)
            if key not in found:
                flag_circuit = zc.zf.build_circuit(dict(fig["flag"], cx=gates))
                found[key] = {
                    "flag": zc._curves(flag_circuit, "flag", table_id),
                    "msmt": zc._curves(
                        zc.zf.build_circuit(fig["msmt"]), "msmt", table_id
                    ),
                }
    # Collapse exact conditional-curve pairs to the 73 precomputed classes.
    groups = []
    for key, curves in found.items():
        for group in groups:
            if all(
                zc._same_ratio(curves[m], group["curves"][m]) for m in ("flag", "msmt")
            ):
                group["members"].append(key)
                break
        else:
            groups.append({"curves": curves, "members": [key]})
    return groups


def run():
    classes = json.loads(CLASSES.read_text(encoding="utf-8"))
    if classes["candidate_curve_pair_classes"] != 73:
        raise ValueError("expected the archived 73 exact curve-pair classes")
    groups = _curves_by_class()
    if len(groups) != 73:
        raise ValueError(f"reconstructed {len(groups)} classes, expected 73")
    grid_points, rows = [], []
    box = ((2.975, 2.985), (15.05, 15.15))
    all_pairs = []
    domains = []
    for i, group in enumerate(groups, 1):
        cflag = _strict_coefficient(group["curves"]["flag"])
        cmsmt = _strict_coefficient(group["curves"]["msmt"])
        qflag = _values(group["curves"]["flag"], P_GRID)
        qmsmt = _values(group["curves"]["msmt"], P_GRID)
        # One common convex weight vector applies to all 20 p values and both methods.
        point = (
            sum(q / p**2 for q, p in zip(qflag, P_GRID)) / 20,
            sum(q / p**2 for q, p in zip(qmsmt, P_GRID)) / 20,
        )
        pairs = [(a / p**2, b / p**2) for a, b, p in zip(qflag, qmsmt, P_GRID)]
        all_pairs.extend(pairs)
        vertices = _hull(pairs)
        domains.append(
            dict(
                curve_class=i,
                vertices=vertices,
                intersects=_intersects_box(vertices, box),
            )
        )
        grid_points.append(point)
        rows.append(
            {
                "curve_class": i,
                "members": len(group["members"]),
                "flag_strict_C": cflag,
                "msmt_strict_C": cmsmt,
                "flag_20pt_C": point[0],
                "msmt_20pt_C": point[1],
                "flag_delta_from_2.98": cflag - 2.98,
                "msmt_delta_from_15.1": cmsmt - 15.1,
            }
        )
    hull = _hull(all_pairs)
    fig21_metadata = json.loads(PAPER21.read_text(encoding="utf-8"))
    return {
        "paper_reproduced": False,
        "paper": "Zen et al., PRX 15, 041012 (2025), Fig. 9b and Fig. 21a/b",
        "scope": "73 exact Fig. 9b conditional curve-pair classes from the archived 384 qualifying class/table pairs",
        "circuit_identity": {
            "same": False,
            "shared_grid_flag_fit": 2.98,
            "fig9b": "Surface-17 logical-zero preparation (Fig. 8e flag and Fig. 9a stabilizer-measurement baseline)",
            "fig21": "Surface-17 all (Appendix M) and grid (Fig. 8e or alternative author orders). Fig. 21a is acceptance and Fig. 21b is conditional error.",
            "interpretation": "The grid flag curve shares the 2.98 label. All-to-all is not the stabilizer-measurement baseline. The numerical-coefficient consistency question is tested conditionally on the Fig. 9b pair only.",
        },
        "fig9b_paper_fit": {
            "flag": 2.98,
            "msmt": 15.1,
            "ratio_msmt_over_flag": 15.1 / 2.98,
            "rounding_intervals": {"flag": [2.975, 2.985], "msmt": [15.05, 15.15]},
        },
        "fig21_paper_fit": FIG21_FITS,
        "fig21_reference_description": fig21_metadata["source"],
        "strict_low_noise": {
            "definition": "coefficient of p^2 in the exact conditional logical-error series Q(p), obtained from integer fault-path polynomials; not a finite-range fitted parameter",
            "flag_range": [
                min(r["flag_strict_C"] for r in rows),
                max(r["flag_strict_C"] for r in rows),
            ],
            "msmt_range": [
                min(r["msmt_strict_C"] for r in rows),
                max(r["msmt_strict_C"] for r in rows),
            ],
            "flag_matches_2.98_rounding_count": sum(
                2.975 <= r["flag_strict_C"] < 2.985 for r in rows
            ),
            "msmt_matches_15.1_rounding_count": sum(
                15.05 <= r["msmt_strict_C"] < 15.15 for r in rows
            ),
            "ratio_range": [
                min(r["msmt_strict_C"] / r["flag_strict_C"] for r in rows),
                max(r["msmt_strict_C"] / r["flag_strict_C"] for r in rows),
            ],
            "flag_to_msmt_multiplier_range": [
                min(r["flag_strict_C"] / r["msmt_strict_C"] for r in rows),
                max(r["flag_strict_C"] / r["msmt_strict_C"] for r in rows),
            ],
        },
        "common_nonnegative_weights": {
            "p_grid": P_GRID,
            "rule": "one shared convex weight vector over the same 20 p values for both Fig. 9b curves; each coordinate is the weighted mean q(p)/p^2",
            "target_box": box,
            "hull_vertices": hull,
            "intersects_target_box": any(d["intersects"] for d in domains),
            "class_domains": domains,
            "all_classes_relaxed_hull_intersects": _intersects_box(hull, box),
            "all_p_msmt_max": max(v[1] for v in all_pairs),
            "all_p_flag_max": max(v[0] for v in all_pairs),
            "flag_20pt_range": [
                min(x[0] for x in grid_points),
                max(x[0] for x in grid_points),
            ],
            "msmt_20pt_range": [
                min(x[1] for x in grid_points),
                max(x[1] for x in grid_points),
            ],
        },
        "source_files": [
            "results/zen-curve-classes-20261218/metrics.json",
            "results/zen-joint-recovery-20261218/metrics.json",
            "references/zen-fig9.json",
            "references/zen-table1.json",
            "references/zen-fig21-surface.json",
        ],
        "results": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output
    data = run()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with out.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(data["results"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data["results"])


if __name__ == "__main__":
    main()
