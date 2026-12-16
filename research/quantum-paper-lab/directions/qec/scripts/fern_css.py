"""Fern et al. [[7,1,3]] CSS concatenation map: bisection and iteration."""

import argparse
import csv
import json
import math
from pathlib import Path

PAPER_URL = "https://arxiv.org/pdf/quant-ph/0409084v2"
TOL_XC = 5e-7
TOL_BC = 5e-7
TOL_THETA = 5e-7
TOL_K = 5e-7
TOL_ESTIMATE = 5e-6
BISECTION_STEPS = 60
FIXED_BISECTION_STEPS = 80
DEFAULT_DEPTH = 120
DEPTHS = (15, 20, 25, 30, 40, 60, 120, 240)
CONVERGENCE_EPS = 1e-12
OUTCOME_STEPS = 2000
SIDE_DELTAS = (1e-3, 1e-4, 1e-5)
INTERIOR_RADII = (0.25, 0.5, 0.75, 0.9)
INTERIOR_ANGLES = tuple(math.pi * k / 8 for k in (0, 1, 2, 3, 4))
LEMMA_5_10_BOUND = 512.0


def g(a, b):
    return a**3 * (7.0 - 3.0 * a**4 - 21.0 * b**4) / 4.0


def step(a, b):
    """Apply one concatenation level to the two Pauli transfer components."""
    return g(a, b), g(b, a)


def axis_residual(a):
    return g(a, 0.0) - a


def fixed_root():
    lo, hi = 1e-12, 1.0 - 1e-9
    if not (axis_residual(lo) < 0.0 < axis_residual(hi)):
        raise ValueError("fixed-point bracket does not change sign")
    for _ in range(FIXED_BISECTION_STEPS):
        mid = (lo + hi) / 2.0
        if axis_residual(mid) <= 0.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def bisect_predicate(predicate, lo, hi):
    if not predicate(lo) or predicate(hi):
        raise ValueError("bisection bracket does not separate the predicates")
    for _ in range(BISECTION_STEPS):
        mid = (lo + hi) / 2.0
        if predicate(mid):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def boundary_critical(depth=DEFAULT_DEPTH):
    """Largest angle reaching the identity target within the given depth."""
    def reaches_identity(x):
        return outcome(math.sin(x), math.cos(x), depth)[0] == "[0,1]"

    theta = bisect_predicate(reaches_identity, 0.0, math.pi / 4.0)
    return theta, math.cos(theta)


def axis_critical_by_iteration(depth=DEFAULT_DEPTH):
    return bisect_predicate(
        lambda b: outcome(0.0, b, depth)[0] != "[0,1]", 0.0, 0.99
    )


def outcome(a, b, max_steps=OUTCOME_STEPS, eps=CONVERGENCE_EPS):
    for count in range(1, max_steps + 1):
        a, b = step(a, b)
        if abs(a) <= eps:
            if abs(b) <= eps:
                return "[0,0]", count
            if abs(b - 1.0) <= eps:
                return "[0,1]", count
            if abs(b + 1.0) <= eps:
                return "[0,-1]", count
        if abs(b) <= eps:
            if abs(a - 1.0) <= eps:
                return "[1,0]", count
            if abs(a + 1.0) <= eps:
                return "[-1,0]", count
    return "unconverged", max_steps


def critical_sides(xc, theta_c):
    rows = []
    for delta in SIDE_DELTAS:
        axis_lo, axis_lo_steps = outcome(0.0, xc - delta)
        axis_hi, axis_hi_steps = outcome(0.0, xc + delta)
        th_lo, th_hi = theta_c - delta, theta_c + delta
        bnd_lo, bnd_lo_steps = outcome(math.sin(th_lo), math.cos(th_lo))
        bnd_hi, bnd_hi_steps = outcome(math.sin(th_hi), math.cos(th_hi))
        expected = (
            axis_lo == "[0,0]"
            and axis_hi == "[0,1]"
            and bnd_lo == "[0,1]"
            and bnd_hi == "[0,0]"
        )
        rows.append(
            {
                "delta": delta,
                "axis_minus": {"outcome": axis_lo, "steps": axis_lo_steps},
                "axis_plus": {"outcome": axis_hi, "steps": axis_hi_steps},
                "boundary_minus": {
                    "theta": th_lo,
                    "outcome": bnd_lo,
                    "steps": bnd_lo_steps,
                },
                "boundary_plus": {
                    "theta": th_hi,
                    "outcome": bnd_hi,
                    "steps": bnd_hi_steps,
                },
                "expected_sides": expected,
            }
        )
    return {
        "deltas": list(SIDE_DELTAS),
        "rows": rows,
        "all_expected": all(r["expected_sides"] for r in rows),
    }


def depth_sensitivity(xc):
    rows = []
    for depth in DEPTHS:
        theta, bc = boundary_critical(depth)
        axis_xc = axis_critical_by_iteration(depth)
        rows.append(
            {
                "depth": depth,
                "theta_c": theta,
                "bc": bc,
                "theta_difference_from_paper": theta - 0.383572,
                "bc_difference_from_paper": bc - 0.927334,
                "theta_passed": abs(theta - 0.383572) <= TOL_THETA,
                "bc_passed": abs(bc - 0.927334) <= TOL_BC,
                "axis_xc_by_iteration": axis_xc,
                "axis_xc_error_from_fixed_root": axis_xc - xc,
            }
        )
    reference = next(r for r in rows if r["depth"] == max(DEPTHS))
    for row in rows:
        row["theta_difference_from_depth_240"] = row["theta_c"] - reference["theta_c"]
    return {
        "convergence_eps": CONVERGENCE_EPS,
        "rows": rows,
        "shallowest_passing_depth": min(
            (r["depth"] for r in rows if r["theta_passed"] and r["bc_passed"]),
            default=None,
        ),
    }


def interior_supplement():
    counts = {}
    point_count = 0
    max_steps = 0
    max_one_step_radius = 0.0
    max_iterate_radius = 0.0
    all_converged = True
    for radius in INTERIOR_RADII:
        for angle in INTERIOR_ANGLES:
            point_count += 1
            a, b = radius * math.cos(angle), radius * math.sin(angle)
            c, d = step(a, b)
            max_one_step_radius = max(max_one_step_radius, math.hypot(c, d))
            label, used = outcome(a, b)
            counts[label] = counts.get(label, 0) + 1
            max_steps = max(max_steps, used)
            all_converged = all_converged and label != "unconverged"
            x, y = a, b
            for _ in range(used):
                x, y = step(x, y)
                max_iterate_radius = max(max_iterate_radius, math.hypot(x, y))
    return {
        "points": point_count,
        "radii": list(INTERIOR_RADII),
        "angles_rad": list(INTERIOR_ANGLES),
        "outcomes": dict(sorted(counts.items())),
        "max_steps": max_steps,
        "max_one_step_radius": max_one_step_radius,
        "max_iterate_radius": max_iterate_radius,
        "all_converged": all_converged,
        "all_within_unit_disk": max(max_one_step_radius, max_iterate_radius)
        <= 1.0 + 1e-12,
        "note": "Deterministic spot check inside the radius; not a global proof.",
    }


def comparison_rows(computed):
    specs = (
        ("x_c", 0.870807, computed["xc"], TOL_XC),
        ("b_c", 0.927334, computed["bc"], TOL_BC),
        ("theta_c", 0.383572, computed["theta_c"], TOL_THETA),
        ("k", 1.691859, computed["k"], TOL_K),
        (
            "first_order_estimate",
            6.14726,
            computed["first_order_estimate"],
            TOL_ESTIMATE,
        ),
    )
    rows = []
    for metric, original, actual, tolerance in specs:
        difference = actual - original
        rows.append(
            {
                "metric": metric,
                "paper_value": original,
                "actual": actual,
                "signed_difference": difference,
                "tolerance": tolerance,
                "passed": abs(difference) <= tolerance,
            }
        )
    return rows


def evaluate():
    xc = fixed_root()
    residual = abs(g(xc, 0.0) - xc)
    theta_c, bc = boundary_critical(DEFAULT_DEPTH)
    k = (21.0 / 4.0) * xc**2 * (1.0 - xc**4)
    estimate = 63.0 * xc**3 / (4.0 * k)
    computed = {
        "xc": xc,
        "fixed_point_residual": residual,
        "theta_c": theta_c,
        "bc": bc,
        "k": k,
        "first_order_estimate": estimate,
    }
    rows = comparison_rows(computed)
    consistency = {
        "xc_rounds_at_6_decimals_to": round(xc, 6),
        "k_rounds_at_6_decimals_to": round(k, 6),
        "estimate_rounds_at_5_decimals_to": round(estimate, 5),
        "failed_metrics": [r["metric"] for r in rows if not r["passed"]],
    }
    return {
        "source": {
            "citation": "Fern, Kempe, Simic, Sastry, Generalized Performance of Concatenated Quantum Codes - a dynamical systems approach",
            "url": PAPER_URL,
            "scope": "p.9 analysis and p.10 VI.A.1 [[7,1,3]] CSS two-component map",
            "tolerance_rule": "half unit in the last displayed digit",
        },
        "model": {
            "map": "h([a,b])=[g(a,b),g(b,a)]",
            "g": "g(a,b)=a^3(7-3a^4-21b^4)/4",
            "domain": "a^2+b^2 <= 1",
            "state_role": "one row of the Pauli transfer matrix iterated under concatenated error correction",
            "reference_points": {
                "unital_axis": "a = 0",
                "origin_fixed_point": list(step(0.0, 0.0)),
                "convergence_target_used_for_bisection": [0.0, 1.0],
            },
        },
        "budget": {
            "training": False,
            "sampling": False,
            "randomness": None,
            "boundary_bisection_steps": BISECTION_STEPS,
            "fixed_point_bisection_steps": FIXED_BISECTION_STEPS,
            "default_iteration_depth": DEFAULT_DEPTH,
            "convergence_eps": CONVERGENCE_EPS,
        },
        "paper_reproduced": False,
        "computed": computed,
        "precision_check": {
            "xc_closed_form": math.sqrt((math.sqrt(57) - 3) / 6),
            "k_closed_form": 7 * (9 - math.sqrt(57)) / 6,
            "estimate_using_printed_x": 63 * 0.870807**3 / (4 * k),
            "estimate_using_printed_x_and_k": 63 * 0.870807**3 / (4 * 1.691859),
        },
        "comparisons": rows,
        "inconsistencies": consistency,
        "lemma_5_10_context": {
            "stated_bound": LEMMA_5_10_BOUND,
            "role": "stated upper bound, not a simulated quantity or the true value",
            "first_order_estimate_below_bound": estimate < LEMMA_5_10_BOUND,
            "estimate_to_bound_ratio": estimate / LEMMA_5_10_BOUND,
        },
        "critical_sides": critical_sides(xc, theta_c),
        "depth_sensitivity": depth_sensitivity(xc),
        "interior_supplement": interior_supplement(),
        "limitations": [
            "Finite-depth iterations and finite bisection do not constitute a proof over the full disk.",
            "Only the two-component [[7,1,3]] CSS map is covered; four-component maps, other codes, and other theorems are outside scope.",
            "The 6.14726 quantity is the paper's first-order estimate, not the true critical value; 512 is Lemma 5.10's bound.",
        ],
    }


def run(output):
    result = evaluate()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    metrics = run(parser.parse_args().output)
    print(json.dumps(metrics["comparisons"], ensure_ascii=False, indent=2))
