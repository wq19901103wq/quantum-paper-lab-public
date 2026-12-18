"""Infer a common Fig. 1 noise bias from the hashing curve alone."""

import argparse
import csv
import json
import math
from pathlib import Path

import smith_rates as rates
from fractions import Fraction as F
import shor_tail as cert

RATES = Path(__file__).resolve().parents[1] / "results/smith-rates-20261217"
RMAX = 1e8
ITERATIONS = 72


def probabilities(p, r):
    """Solve q_hi/q_lo=r and q_hi+q_lo-q_hi*q_lo=p."""
    if not 0 <= p < 1 or r < 1:
        raise ValueError("require 0 <= p < 1 and r >= 1")
    qlo = 2 * p / (1 + r + math.sqrt((1 + r) ** 2 - 4 * r * p))
    return qlo, (p - qlo) / (1 - qlo)


def hash_at(p, r):
    if r < 1:
        r = 1 / r
    qlo, qhi = probabilities(p, r)
    return 1 - rates.h2(qlo) - rates.h2(qhi)


def repetition_rate_r(m, p, r, reverse=False):
    # The figure's body direction is qx>qz; the inferred r is the
    # magnitude, so X receives the larger and Z the smaller probability.
    qz, qx = probabilities(p, r)
    if reverse:
        qx, qz = qz, qx
    return rate_axes(m, qx, qz)


def rate_axes(m, qx, qz):
    hx_terms = []
    for weight in range(m // 2 + 1):
        a = qx**weight * (1 - qx) ** (m - weight)
        b = qx ** (m - weight) * (1 - qx) ** weight
        multiplicity = math.comb(m, weight)
        if 2 * weight == m:
            multiplicity //= 2
        mass = a + b
        if mass:
            hx_terms.append(multiplicity * mass * rates.h2(b / mass))
    logical_z = (1 - (1 - 2 * qz) ** m) / 2
    return (1 - math.fsum(hx_terms) - rates.h2(logical_z)) / m


def r_at_hash(p, target):
    """Invert on r>=1; the entropy sum falls as the axes become unequal."""
    left, right = hash_at(p, 1.0), hash_at(p, RMAX)
    if target < left or target > right:
        raise ValueError("observed hashing interval outside r search bounds")
    lo, hi = 1.0, RMAX
    for _ in range(ITERATIONS):
        mid = (lo + hi) / 2
        if hash_at(p, mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def fit_bias(rows):
    intercept, slope = rates.fit_x_ticks()
    half = rates.STROKE_HALF_WIDTH * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
    points = []
    for row in rows:
        x, y = int(row["x"]), int(row["hash_y"])
        p = intercept + slope * x
        center = (rates.Y_ZERO - y) * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
        if rates.PLOT_LEFT <= x <= rates.PLOT_RIGHT and 0 < center - half and p < 0.30:
            points.append((x, p, center))
    intervals = []
    for x, p, center in points:
        rlo = r_at_hash(p, center - half)
        rhi = r_at_hash(p, center + half)
        intervals.append((x, rlo, rhi))
    common_lo = max(item[1] for item in intervals)
    common_hi = min(item[2] for item in intervals)
    if common_lo > common_hi:
        raise RuntimeError("no common constant-bias interval under fixed stroke width")
    return intercept, slope, half, points, intervals, common_lo, common_hi


def rate_bounds(p, low, high, reverse):
    # Each axis can only degrade coherent information. At fixed p,
    # the smaller axis decreases with r, the larger one increases.
    a0, b0 = probabilities(p, low)
    a1, b1 = probabilities(p, high)

    def envelope(a, b):
        qx, qz = (a, b) if reverse else (b, a)
        return max(rate_axes(m, qx, qz) for m in range(1, rates.MAX_M + 1))

    return [envelope(a0, b1), envelope(a1, b0)]


def enclosing_axes(p, r):
    # Independently enclose each solution of a+b-ab=p at b/a=r.
    grid = 10**9
    p, r = F(str(p)), F(str(r))

    def bounds(factor):
        lo, hi = 0, grid // 2
        while hi - lo > 1:
            j = (lo + hi) // 2
            x = F(j, grid)
            if x + factor * x * (1 - x) < p:
                lo = j
            else:
                hi = j
        return F(lo, grid), F(hi, grid)

    return bounds(r), bounds(1 / r)


def exact_rate(m, x, z):
    # Homogeneous binary entropy bounds allow us to sum over syndrome
    # classes before rounding. Each complementary pair occurs only once.
    odd = (1 - (1 - 2 * z) ** m) / 2
    lo, hi = cert.binary_entropy_bits_bounds(odd, 1 - odd)
    for w in range(m // 2 + 1):
        count = math.comb(m, w) // (2 if 2 * w == m else 1)
        a = count * x**w * (1 - x) ** (m - w)
        b = count * x ** (m - w) * (1 - x) ** w
        l, h = cert.binary_entropy_bits_bounds(a, b)
        lo += l
        hi += h
    return ((cert.SCALE - hi) // m, -((lo - cert.SCALE) // m))


def exact_envelope(p, low, high, rev):
    a0, b0 = enclosing_axes(p, low)
    a1, b1 = enclosing_axes(p, high)

    def at(a, b, d):
        x, z = (a, b) if rev else (b, a)
        return max(exact_rate(m, x, z)[d] for m in range(1, rates.MAX_M + 1))

    return [str(at(a0[1], b1[1], 0)), str(at(a1[0], b0[0], 1))]


def check_window(points, half):
    low, high = 8.9954, 9.0077
    under = max((center - half - hash_at(p, low), x) for x, p, center in points)
    over = max((hash_at(p, high) - center - half, x) for x, p, center in points)
    if min(under[0], over[0]) <= 1e-12:
        raise ValueError("bias interval not bracketed")
    out = {
        "outer_interval": [low, high],
        "low_violation_rate_x": under,
        "high_violation_rate_x": over,
    }
    for direction, rev in (("body", False), ("caption", True)):
        out[direction] = {
            str(p): rate_bounds(p, low, high, rev) for p in (0.2945, 0.2955)
        }
        out[direction + "_scaled"] = {
            str(p): exact_envelope(p, low, high, rev) for p in (0.2945, 0.2955)
        }
    out["scale_digits"] = cert.SCALE_DIGITS
    return out


def calculate():
    with (RATES / "reference.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    intercept, slope, half, points, intervals, lo, hi = fit_bias(rows)
    r = (lo + hi) / 2
    table = []
    for row in rows:
        x, hy, by = int(row["x"]), int(row["hash_y"]), int(row["best_y"])
        p = intercept + slope * x
        qlo, qhi = probabilities(p, r)
        hrate = 1 - rates.h2(qlo) - rates.h2(qhi)
        best, m = max(
            (repetition_rate_r(m, p, r), m) for m in range(1, rates.MAX_M + 1)
        )
        other, other_m = max(
            (repetition_rate_r(m, p, r, True), m) for m in range(1, rates.MAX_M + 1)
        )
        calc_best = max(0.0, best)
        paper_hash = max(
            0.0, (rates.Y_ZERO - hy) * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
        )
        paper_best = max(
            0.0, (rates.Y_ZERO - by) * 0.1 / (rates.Y_ZERO - rates.Y_POINT_ONE)
        )
        table.append(
            {
                "x": x,
                "p_fit": p,
                "hash_y": hy,
                "best_y": by,
                "paper_hash_rate": paper_hash,
                "predicted_hash_rate": max(0, hrate),
                "hash_delta": max(0, hrate) - paper_hash,
                "paper_best_rate": paper_best,
                "predicted_best_rate": calc_best,
                "best_delta": calc_best - paper_best,
                "best_m": m,
                "caption_best_rate": max(0, other),
                "caption_m": other_m,
                "caption_delta": max(0, other) - paper_best,
                "frame": rates.PLOT_LEFT <= x <= rates.PLOT_RIGHT,
            }
        )
    hash_rows = [t for t in table if t["frame"] and t["paper_hash_rate"] > half]
    best_rows = [t for t in table if t["frame"] and t["paper_best_rate"] > half]

    def optimum(reverse):
        return max(
            (rates.bisect_zero(lambda p, m=m: repetition_rate_r(m, p, r, reverse)), m)
            for m in range(1, rates.MAX_M + 1)
        )

    threshold, best_m = optimum(False)
    other_root, other_m = optimum(True)
    hash_threshold = rates.bisect_zero(lambda p: hash_at(p, r))
    r9 = {}
    for name in ("qz_over_qx_9", "qx_over_qz_9"):
        roots = [
            (
                rates.bisect_zero(
                    lambda p, m=m, name=name: rates.repetition_rate(m, p, name)
                ),
                m,
            )
            for m in range(1, rates.MAX_M + 1)
        ]
        root, root_m = max(roots)
        r9[name] = {"best_threshold": root, "m_at_threshold": root_m}
    r9_hash = rates.bisect_zero(lambda p: rates.hashing_rate(p, "qx_over_qz_9"))
    return {
        "paper": "Smith & Smolin, quant-ph/0604107v2, Fig. 1 p. 3",
        "calibration": {
            "x_intercept": intercept,
            "x_slope": slope,
            "y_zero": rates.Y_ZERO,
            "y_rate_0_1": rates.Y_POINT_ONE,
            "stroke_half_width_rate": half,
        },
        "hash_only_inversion": {
            "valid_hash_points": len(points),
            "common_r_interval": [lo, hi],
            "chosen_r_midpoint": r,
            "interval_width": hi - lo,
            "ratio_solutions": [r, 1 / r],
            "monotonicity_basis": "Set a=qlo, b=qhi=(p-a)/(1-a). For p<=0.30, 0<a<b<1/2 for r>1 and db/da=-(1-p)/(1-a)^2=-(1-b)/(1-a); thus d[H2(a)+H2(b)]/da=H2'(a)-(1-b)/(1-a)H2'(b)>0. Since a decreases as r grows, hashing rises. Inversion is bracketed by r=1 and 1e8.",
        },
        "window_check": check_window(points, half),
        "prediction": {
            "best_threshold": threshold,
            "best_threshold_delta_from_0.295": threshold - 0.295,
            "m_at_threshold": best_m,
            "caption_threshold": other_root,
            "caption_threshold_delta_from_0.295": other_root - 0.295,
            "caption_m_at_threshold": other_m,
            "caption_within_stroke": sum(
                abs(t["caption_delta"]) <= half for t in best_rows
            ),
            "whole_path": {
                k: sum(abs(t[k]) <= half for t in table)
                for k in ("hash_delta", "best_delta", "caption_delta")
            },
            "whole_path_n": len(table),
            "hashing_threshold": hash_threshold,
            "hashing_delta_from_0.274": hash_threshold - 0.274,
            "best_valid_points": len(best_rows),
            "best_within_stroke": sum(abs(t["best_delta"]) <= half for t in best_rows),
            "hash_valid_points": len(hash_rows),
            "hash_within_stroke": sum(abs(t["hash_delta"]) <= half for t in hash_rows),
            "r9_direct_thresholds": r9,
            "r9_direct_hashing_threshold": r9_hash,
        },
        "comparison_rows": table,
        "point_r_intervals": [
            {"x": x, "r_min": a, "r_max": b} for x, a, b in intervals
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    out = parser.parse_args().output
    out.parent.mkdir(parents=True, exist_ok=True)
    data = calculate()
    rows = data.pop("comparison_rows")
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
