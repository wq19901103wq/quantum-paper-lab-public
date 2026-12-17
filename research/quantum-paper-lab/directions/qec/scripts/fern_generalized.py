#!/usr/bin/env python3
"""Generalized Shor Bloch-axis maps from Fern et al., section V.B."""

import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rahn


TOLERANCE = 5e-7
SIDE_OFFSET = 1e-6


def g(n, p):
    """Probability of a majority error, counting an even tie with weight 1/2."""
    strict_majority = sum(
        math.comb(n, k) * p**k * (1.0 - p) ** (n - k)
        for k in range(n // 2 + 1, n + 1)
    )
    if n % 2 == 0:
        k = n // 2
        strict_majority += 0.5 * math.comb(n, k) * p**k * (1.0 - p) ** (n - k)
    return strict_majority


def f(n, t):
    """Bloch-axis map 1 - 2*g_n((1-t)/2), not the error probability g_n."""
    return 1.0 - 2.0 * g(n, (1.0 - t) / 2.0)


def bf(a, x, z):
    return x**a, f(a, z)


def pf(b, x, z):
    return f(b, x), z**b


def right_then_left(a, b, x, z):
    """pf_b after bf_a: [f_b(x**a), f_a(z)**b]."""
    return f(b, x**a), f(a, z) ** b


def left_then_right(a, b, x, z):
    """bf_a after pf_b: [f_b(x)**a, f_a(z**b)]."""
    return f(b, x) ** a, f(a, z**b)


def nine_as_printed(x, z):
    """The separate nine-bit expression printed in the paper: [f3(x)^3,f3(z^3)]."""
    # Reuse Rahn's independently implemented nine-bit Shor recursions.
    return rahn.shor_r(x), rahn.shor_p(z)


def mappings():
    result = {}
    for a, b in ((3, 3), (5, 5), (3, 5)):
        result[f"({a},{b})_pf_after_bf"] = lambda x, z, a=a, b=b: right_then_left(a, b, x, z)
        result[f"({a},{b})_bf_after_pf"] = lambda x, z, a=a, b=b: left_then_right(a, b, x, z)
    result["nine_original_printed"] = nine_as_printed
    return result


def _bisect_fixed(axis_map, lo, hi):
    flo = axis_map(lo) - lo
    fhi = axis_map(hi) - hi
    if flo == 0.0:
        return lo
    if fhi == 0.0:
        return hi
    if flo * fhi > 0.0:
        raise ValueError("fixed point is not bracketed")
    for _ in range(100):
        mid = (lo + hi) / 2.0
        fm = axis_map(mid) - mid
        if hi - lo < 2e-15 or fm == 0.0:
            return mid
        if flo * fm <= 0.0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2.0


def _iterate(axis_map, start):
    value = start
    for count in range(1, 10001):
        next_value = axis_map(value)
        if abs(next_value - value) <= 1e-13:
            return next_value, count, True
        value = next_value
    return value, 10000, False


def axis_threshold(axis_map, samples=20000):
    """Find a strict interior fixed point and retain its +/-1e-6 basin checks."""
    roots = []
    previous_x = 0.0
    previous_y = axis_map(previous_x) - previous_x
    for index in range(1, samples + 1):
        current_x = index / samples
        current_y = axis_map(current_x) - current_x
        if current_y == 0.0 and 0.0 < current_x < 1.0:
            roots.append(current_x)
        elif previous_y * current_y < 0.0:
            root = _bisect_fixed(axis_map, previous_x, current_x)
            if 0.0 < root < 1.0 and all(abs(root - item) > 1e-8 for item in roots):
                roots.append(root)
        previous_x, previous_y = current_x, current_y

    for root in roots:
        minus, minus_steps, minus_converged = _iterate(axis_map, root - SIDE_OFFSET)
        plus, plus_steps, plus_converged = _iterate(axis_map, root + SIDE_OFFSET)
        if minus_converged and plus_converged and minus < 1e-8 and plus > 1.0 - 1e-8:
            residual = abs(axis_map(root) - root)
            if residual > 2e-13:
                raise ArithmeticError("fixed-point residual exceeds numerical precision")
            return {
                "fixed_point": root,
                "residual": residual,
                "minus_start": root - SIDE_OFFSET,
                "minus_limit": minus,
                "minus_iterations": minus_steps,
                "plus_start": root + SIDE_OFFSET,
                "plus_limit": plus,
                "plus_iterations": plus_steps,
                "left_converges_to_zero": minus_converged and minus < 1e-8,
                "right_converges_to_one": plus_converged and plus > 1.0 - 1e-8,
                "strict_interior": True,
            }
    raise ValueError("no strict interior threshold passed both side-iteration checks")


def axis_functions(mapping):
    return (
        lambda t: mapping(t, 0.0)[0],
        lambda t: mapping(0.0, t)[1],
    )


PAPER_VALUES = {
    "(5,5)": (0.916208, 0.645611),
    "(3,5)": (0.794438, 0.850432),
}


def printed_intervals():
    """Evaluate the unrounded polynomials at decimal endpoints with exact arithmetic."""
    result = {}
    for code, values in PAPER_VALUES.items():
        a, b = (5, 5) if code == "(5,5)" else (3, 5)
        for axis, y in zip("xz", values):
            def residual(t):
                def poly(n, u):
                    if n == 3:
                        return (3*u-u**3)/2
                    return (15*u-10*u**3+3*u**5)/8
                return (poly(b, t**a) if axis == "x" else poly(a, t)**b) - t
            start = Fraction(str(y))
            values_at = [residual(start + Fraction(k, 2000000)) for k in range(3)]
            result[code + "_" + axis] = {
                "sign_at_printed_half_and_full_unit": [(x > 0) - (x < 0) for x in values_at],
                "compatible_with_six_decimal_truncation": values_at[0] <= 0 < values_at[2],
            }
    return result


def calculate():
    records = {}
    rows = []
    for name, mapping in mappings().items():
        x_map, z_map = axis_functions(mapping)
        x_result = axis_threshold(x_map)
        z_result = axis_threshold(z_map)
        code_key = name.split("_")[0]
        paper = PAPER_VALUES.get(code_key)
        if paper and name.endswith("pf_after_bf"):
            x_paper, z_paper = paper
        else:
            x_paper = z_paper = None
        x_delta = x_result["fixed_point"] - x_paper if x_paper is not None else None
        z_delta = z_result["fixed_point"] - z_paper if z_paper is not None else None
        records[name] = {
            "x_axis": x_result,
            "z_axis": z_result,
            "diagonal_threshold": max(x_result["fixed_point"], z_result["fixed_point"]),
            "paper_x_c": x_paper,
            "paper_z_c": z_paper,
            "x_difference_calculated_minus_paper": x_delta,
            "z_difference_calculated_minus_paper": z_delta,
            "x_pass": abs(x_delta) <= TOLERANCE if x_delta is not None else None,
            "z_pass": abs(z_delta) <= TOLERANCE if z_delta is not None else None,
        }
        rows.append({
            "mapping": name,
            "x_c": x_result["fixed_point"],
            "paper_x_c": x_paper,
            "x_difference": x_delta,
            "x_tolerance": TOLERANCE if x_paper is not None else None,
            "x_pass": records[name]["x_pass"],
            "z_c": z_result["fixed_point"],
            "paper_z_c": z_paper,
            "z_difference": z_delta,
            "z_tolerance": TOLERANCE if z_paper is not None else None,
            "z_pass": records[name]["z_pass"],
            "diagonal_threshold_max_axes": records[name]["diagonal_threshold"],
        })
    return {
        "status": "computed",
        "paper_id": "arxiv:quant-ph/0409084",
        "paper_version": "quant-ph/0409084v2, p. 6, section V.B",
        "tolerance": TOLERANCE,
        "majority_error_definition": "g_n(p)=P[Binomial(n,p)>n/2] plus half the tie probability for even n",
        "bloch_map_definition": "f_n(t)=1-2*g_n((1-t)/2)",
        "compositions": {
            "pf_after_bf": "[f_b(x**a), f_a(z)**b]",
            "bf_after_pf": "[f_b(x)**a, f_a(z**b)]",
        },
        "independent_formula_checks": {
            "f1_t": "t",
            "f2_t": "t",
            "f3_t": "(3t-t^3)/2",
            "f4_t": "(3t-t^3)/2",
            "f5_t": "(15t-10t^3+3t^5)/8",
            "f6_t": "(15t-10t^3+3t^5)/8",
            "f3_expected_checked": all(abs(f(3, t) - (3*t-t**3)/2) < 1e-13 for t in (0.0, 0.17, 0.5, 0.93, 1.0)),
            "f5_expected_checked": all(abs(f(5, t) - (15*t-10*t**3+3*t**5)/8) < 1e-13 for t in (0.0, 0.17, 0.5, 0.93, 1.0)),
        },
        "paper_values": {
            "[[25,1,5]]": {"x_c": PAPER_VALUES["(5,5)"][0], "z_c": PAPER_VALUES["(5,5)"][1]},
            "[[15,1,3]]": {"x_c": PAPER_VALUES["(3,5)"][0], "z_c": PAPER_VALUES["(3,5)"][1]},
        },
        "maps": records,
        "decimal_diagnostic": printed_intervals(),
        "diagonal_rule": "critical x=z threshold is the larger of the x-axis and z-axis thresholds",
        "nine_bit_note": "The printed [f3(x)^3,f3(z^3)] equals the reversed composition for (3,3), not pf_3 after bf_3.",
        "nine_bit_rahn_crosscheck": {
            "printed_x_uses": "rahn.shor_r(x) = f3(x)**3",
            "printed_z_uses": "rahn.shor_p(z) = f3(z**3)",
        },
    }, rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    metrics, rows = calculate()
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = output_path.with_name("comparison.csv")
    fields = list(rows[0])
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
