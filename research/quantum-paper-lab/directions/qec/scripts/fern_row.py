"""Fern et al. [[7,1,3]] CSS four-component off-diagonal iteration."""

import argparse
import csv
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path

from fern_css import fixed_root

PAPER_URL = "https://arxiv.org/pdf/quant-ph/0409084v2"
TARGET = (1.0, 0.0, 0.0, 0.0)
CONVERGENCE_EPS = 1e-12
MAIN_EPSILON = 0.3
MAX_LEVELS = 120
RECHECK_LEVELS = 240
GRID_INDICES = range(1, 301)
PRINTED_XC = 0.870807
DECIMAL_PRECISION = 70
DECIMAL_CHECK_INDICES = (1, 74, 75, 252, 253, 300)


def g(a, b, c, d):
    return (
        7.0 * a**3 / 4.0
        - 3.0 * a**7 / 4.0
        - 21.0 * a**3 * (b**4 + c**4 + d**4) / 4.0
        + 63.0 * a * b**2 * c**2 * d**2 / 2.0
    )


def step(row):
    """The XY entry in the X row carries the extra minus sign on p. 9."""
    a, b, c, d = row
    return g(a, b, c, d), g(b, c, d, a), -g(c, d, a, b), g(d, a, b, c)


def necessary_conditions(row):
    """Two necessary row conditions, evaluated without normalization."""
    a, b, c, d = row
    eq21_lhs = a * a + b * b + c * c + d * d
    xi_lhs = abs(a) + math.sqrt(b * b + c * c + d * d)
    return {
        "eq21_lhs": eq21_lhs,
        "eq21_margin": 1.0 - eq21_lhs,
        "eq21_satisfied": eq21_lhs <= 1.0,
        "xi_xx_xy_xz_lhs": xi_lhs,
        "xi_xx_xy_xz_margin": 1.0 - xi_lhs,
        "xi_xx_xy_xz_satisfied": xi_lhs <= 1.0,
    }


def initial_row(epsilon, xc):
    return xc + 7.0 * epsilon**4, epsilon, epsilon, epsilon


def component_errors(row):
    return tuple(abs(value - target) for value, target in zip(row, TARGET))


def iterate(epsilon, max_levels, xc, *, continue_after_hit=False):
    initial = initial_row(epsilon, xc)
    row = initial
    first_round = None
    levels_run = 0
    for level in range(1, max_levels + 1):
        row = step(row)
        levels_run = level
        if first_round is not None:
            if max(component_errors(row)) > CONVERGENCE_EPS:
                raise ArithmeticError("trajectory left the convergence tolerance")
        elif max(component_errors(row)) <= CONVERGENCE_EPS:
            first_round = level
            if not continue_after_hit:
                break
    errors = component_errors(row)
    return {
        "epsilon": epsilon,
        "initial": list(initial),
        "initial_necessary_conditions": necessary_conditions(initial),
        "max_levels": max_levels,
        "levels_run": levels_run,
        "converged": first_round is not None,
        "first_round": first_round,
        "final": list(row),
        "component_errors": list(errors),
        "max_abs_error": max(errors),
    }


def grid_row(epsilon, xc):
    primary = iterate(epsilon, MAX_LEVELS, xc)
    recheck = iterate(epsilon, RECHECK_LEVELS, xc, continue_after_hit=True)
    result = {
        "epsilon": epsilon,
        "initial_a": primary["initial"][0],
        **primary["initial_necessary_conditions"],
        "converged_120": primary["converged"],
        "first_round_120": primary["first_round"],
        "final_120": primary["final"],
        "component_errors_120": primary["component_errors"],
        "max_abs_error_120": primary["max_abs_error"],
        "converged_240": recheck["converged"],
        "first_round_240": recheck["first_round"],
        "max_abs_error_at_level_240": recheck["max_abs_error"],
        "recheck_matches": (
            recheck["converged"] == primary["converged"]
            and recheck["first_round"] == primary["first_round"]
        ),
    }
    return result


def condition_at(epsilon, xc, condition):
    return necessary_conditions(initial_row(epsilon, xc))[condition]


def condition_boundary(xc, condition):
    lo, hi = 0.0, MAIN_EPSILON
    if not condition_at(lo, xc, condition) or condition_at(hi, xc, condition):
        raise ValueError("condition boundary is not bracketed")
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if condition_at(mid, xc, condition):
            lo = mid
        else:
            hi = mid
    return {
        "estimated_epsilon": (lo + hi) / 2.0,
        "passing_bracket_endpoint": lo,
        "failing_bracket_endpoint": hi,
        "bisection_steps": 80,
    }


def decimal_g(a, b, c, d):
    four = Decimal(4)
    return (
        Decimal(7) * a**3 / four
        - Decimal(3) * a**7 / four
        - Decimal(21) * a**3 * (b**4 + c**4 + d**4) / four
        + Decimal(63) * a * b**2 * c**2 * d**2 / Decimal(2)
    )


def decimal_step(row):
    a, b, c, d = row
    return (
        decimal_g(a, b, c, d),
        decimal_g(b, c, d, a),
        -decimal_g(c, d, a, b),
        decimal_g(d, a, b, c),
    )


def decimal_fixed_root():
    lo = Decimal("1e-60")
    hi = Decimal(1) - Decimal("1e-60")

    def residual(a):
        return decimal_g(a, Decimal(0), Decimal(0), Decimal(0)) - a

    for _ in range(240):
        mid = (lo + hi) / 2
        if residual(mid) <= 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def decimal_cross_checks(grid):
    """Independent 70-digit root, conditions and iteration at selected cases."""
    by_index = {round(row["epsilon"] * 1000): row for row in grid}
    with localcontext() as context:
        context.prec = DECIMAL_PRECISION
        one = Decimal(1)
        tolerance = Decimal("1e-12")
        xc = decimal_fixed_root()
        checks = []
        for index in DECIMAL_CHECK_INDICES:
            epsilon = Decimal(index) / Decimal(1000)
            initial = (xc + Decimal(7) * epsilon**4, epsilon, epsilon, epsilon)
            a, b, c, d = initial
            eq21_lhs = a * a + b * b + c * c + d * d
            xi_lhs = abs(a) + (b * b + c * c + d * d).sqrt()
            row = initial
            first_round = None
            for level in range(1, MAX_LEVELS + 1):
                row = decimal_step(row)
                errors = tuple(abs(value - target) for value, target in zip(row, map(Decimal, TARGET)))
                if max(errors) <= tolerance:
                    first_round = level
                    break
            float_row = by_index[index]
            difference = max(
                abs(Decimal.from_float(float_value) - decimal_value)
                for float_value, decimal_value in zip(float_row["final_120"], row)
            )
            checks.append(
                {
                    "epsilon": str(epsilon),
                    "eq21_lhs": str(eq21_lhs),
                    "eq21_satisfied": eq21_lhs <= one,
                    "xi_xx_xy_xz_lhs": str(xi_lhs),
                    "xi_xx_xy_xz_satisfied": xi_lhs <= one,
                    "converged_120": first_round is not None,
                    "first_round_120": first_round,
                    "final_120": [str(value) for value in row],
                    "component_errors_120": [str(value) for value in errors],
                    "max_abs_float_decimal_difference": str(difference),
                    "matches_float": (
                        (first_round is not None) == float_row["converged_120"]
                        and first_round == float_row["first_round_120"]
                        and (eq21_lhs <= one) == float_row["eq21_satisfied"]
                        and (xi_lhs <= one) == float_row["xi_xx_xy_xz_satisfied"]
                        and difference <= tolerance
                    ),
                }
            )
        return {
            "precision_digits": DECIMAL_PRECISION,
            "root_bisection_steps": 240,
            "xc": str(xc),
            "xc_abs_float_decimal_difference": str(abs(Decimal.from_float(fixed_root()) - xc)),
            "selected_grid_indices": list(DECIMAL_CHECK_INDICES),
            "selection_reason": "grid endpoints and both sides of the two necessary-condition boundaries",
            "cases": checks,
            "all_match": all(check["matches_float"] for check in checks),
        }


def comparison_rows(main, xc):
    rows = []
    for name, paper, actual in zip(("a", "b", "c", "d"), TARGET, main["final"]):
        difference = actual - paper
        rows.append(
            {
                "role": "primary",
                "metric": f"{name}_at_epsilon_0.3",
                "paper_value": paper,
                "actual": actual,
                "signed_difference": difference,
                "tolerance": CONVERGENCE_EPS,
                "passed": abs(difference) <= CONVERGENCE_EPS,
            }
        )
    rows.append(
        {
            "role": "diagnostic",
            "metric": "xc_printed_diagnostic",
            "paper_value": PRINTED_XC,
            "actual": xc,
            "signed_difference": xc - PRINTED_XC,
            "tolerance": None,
            "passed": None,
        }
    )
    return rows


def evaluate():
    xc = fixed_root()
    main_120 = iterate(MAIN_EPSILON, MAX_LEVELS, xc)
    main_240 = iterate(MAIN_EPSILON, RECHECK_LEVELS, xc, continue_after_hit=True)
    grid = [grid_row(index / 1000.0, xc) for index in GRID_INDICES]
    decimal_checks = decimal_cross_checks(grid)
    comparisons = comparison_rows(main_120, xc)
    eq21_passing = [row["epsilon"] for row in grid if row["eq21_satisfied"]]
    xi_passing = [row["epsilon"] for row in grid if row["xi_xx_xy_xz_satisfied"]]
    slowest = max(grid, key=lambda row: row["first_round_120"] or math.inf)
    main_math_passed = (
        main_120["converged"]
        and main_240["converged"]
        and main_120["first_round"] == main_240["first_round"]
        and all(row["passed"] for row in comparisons if row["role"] == "primary")
    )
    grid_passed = all(
        row["converged_120"] and row["converged_240"] and row["recheck_matches"]
        for row in grid
    )
    return {
        "source": {
            "citation": "Fern, Kempe, Simic, Sastry, Generalized Performance of Concatenated Quantum Codes - a dynamical systems approach",
            "url": PAPER_URL,
            "page_9": PAPER_URL + "#page=9",
            "page_10": PAPER_URL + "#page=10",
            "scope": "pp.9-10, V.D.2 seven-bit CSS four-component off-diagonal example only",
            "author_simulation_code": "not confirmed after PDF/TeX/GitHub and local-project search",
        },
        "model": {
            "g": "7*a^3/4 - 3*a^7/4 - 21*a^3*(b^4+c^4+d^4)/4 + 63*a*b^2*c^2*d^2/2",
            "map": "[g(a,b,c,d),g(b,c,d,a),-g(c,d,a,b),g(d,a,b,c)]",
            "initial": "[xc+7*epsilon^4,epsilon,epsilon,epsilon]",
            "xc_source": "fern_css.fixed_root(), untruncated",
            "target": list(TARGET),
            "normalization": False,
            "eq21_necessary": "a^2+b^2+c^2+d^2 <= 1",
            "xi_xx_xy_xz_necessary": "abs(a)+sqrt(b^2+c^2+d^2) <= 1",
            "single_x_row_realizable_iff": "abs(a)+sqrt(b^2+c^2+d^2) <= 1",
        },
        "budget": {
            "training": False,
            "sampling": False,
            "optimization_or_result_selection": False,
            "primary_max_levels": MAX_LEVELS,
            "recheck_max_levels": RECHECK_LEVELS,
            "grid": {"start": 0.001, "stop": 0.300, "step": 0.001, "points": len(grid)},
            "decimal_precision_digits": DECIMAL_PRECISION,
        },
        "tolerances": {"per_component_absolute": CONVERGENCE_EPS},
        "paper_reproduced": False,
        "mathematical_example_reproduced": main_math_passed and decimal_checks["all_match"],
        "supplementary_grid_passed": grid_passed,
        "xc": xc,
        "printed_xc_diagnostic": {
            "paper_value": PRINTED_XC,
            "signed_difference": xc - PRINTED_XC,
            "used_in_primary_iteration": False,
        },
        "main": {
            "iteration_120": main_120,
            "iteration_240": main_240,
            "mathematical_passed": main_math_passed,
            "initial_valid_quantum_channel": (
                main_120["initial_necessary_conditions"]["eq21_satisfied"]
                and main_120["initial_necessary_conditions"]["xi_xx_xy_xz_satisfied"]
            ),
        },
        "grid_summary": {
            "all_converged_120": all(row["converged_120"] for row in grid),
            "all_converged_240": all(row["converged_240"] for row in grid),
            "all_rechecks_match": all(row["recheck_matches"] for row in grid),
            "eq21_satisfied_count": len(eq21_passing),
            "xi_xx_xy_xz_satisfied_count": len(xi_passing),
            "both_conditions_satisfied_count": sum(
                row["eq21_satisfied"] and row["xi_xx_xy_xz_satisfied"] for row in grid
            ),
            "mathematically_converged_but_failing_a_necessary_condition_count": sum(
                row["converged_120"]
                and not (row["eq21_satisfied"] and row["xi_xx_xy_xz_satisfied"])
                for row in grid
            ),
            "last_eq21_grid_epsilon": max(eq21_passing, default=None),
            "last_xi_xx_xy_xz_grid_epsilon": max(xi_passing, default=None),
            "max_first_round_120": slowest["first_round_120"],
            "max_first_round_epsilon": slowest["epsilon"],
            "finite_grid_is_global_proof": False,
        },
        "necessary_condition_boundaries": {
            "eq21": condition_boundary(xc, "eq21_satisfied"),
            "xi_xx_xy_xz": condition_boundary(xc, "xi_xx_xy_xz_satisfied"),
            "meaning": "initial-row necessary-condition boundaries on epsilon in [0,0.3], not convergence thresholds",
        },
        "grid_records": grid,
        "decimal_cross_checks": decimal_checks,
        "comparisons": comparisons,
        "limitations": [
            "At epsilon=0.3 the mathematical map converges, but the initial row fails both necessary physical conditions and is not normalized.",
            "A realizable X row alone does not certify a channel with other rows specified.",
            "Finite iteration depth and the 300-point grid do not prove convergence for every real epsilon in the interval.",
            "Only the four-component convergence example is evaluated here.",
        ],
    }


def run(output):
    result = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    metrics = run(parser.parse_args().output)
    print(
        json.dumps(
            {
                "xc": metrics["xc"],
                "main": metrics["main"],
                "grid_summary": metrics["grid_summary"],
                "necessary_condition_boundaries": metrics["necessary_condition_boundaries"],
                "decimal_cross_checks_all_match": metrics["decimal_cross_checks"]["all_match"],
                "paper_reproduced": metrics["paper_reproduced"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
