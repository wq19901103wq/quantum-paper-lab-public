"""Exact concatenated-code thresholds from Rahn, Doherty, and Mabuchi (2002).

Scope: the ten Table I entries and the in-text lowest-order estimates on
pp. 8-11 of quant-ph/0206061v1.  The channel is the independent symmetric
depolarizing channel with Bloch eigenvalues

    x = y = z = exp(-gamma*t) = 1 - 4*p/3,

where p is the total error probability, so p = 3*(1 - exp(-gamma*t))/4.

Only the Python standard library is used.  The command line writes metrics.json
at --output and comparison.csv in the same directory.  No training, sampling,
or author code is involved.
"""

import argparse
import csv
import json
import math
from pathlib import Path


PAPER_ID = "quant-ph/0206061v1"
SOURCE_URL = "https://arxiv.org/pdf/quant-ph/0206061v1"
MODEL = (
    "Independent symmetric depolarizing channel: "
    "x=y=z=exp(-gamma*t)=1-4*p/3, with p the total error probability"
)
SCOPE_NOTE = (
    "Selected results from pp. 8-11 only: Table I ten entries and the "
    "in-text lowest-order estimates and underestimations. Not a full-paper reproduction."
)

TOL_FOUR_DECIMAL = 0.00005
TOL_INTEGER_PERCENT = 0.5

CSV_FIELDS = [
    "condition",
    "paper",
    "calculated",
    "signed_difference",
    "tolerance",
    "passed",
]


def _probability(x, name="x"):
    """Validate a probability or channel eigenvalue in [0, 1]."""
    if not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} must be a finite real number")
    value = float(x)
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must lie in [0, 1]")
    return value


def shor_p(x):
    """Shor single-level X recursion P(x) = 3*x**3/2 - x**9/2."""
    x = _probability(x)
    return 1.5 * x**3 - 0.5 * x**9


def shor_r(z):
    """Shor single-level Z recursion R(z) = (3*z/2 - z**3/2)**3."""
    z = _probability(z, "z")
    return (1.5 * z - 0.5 * z**3) ** 3


def shor_prime_xy(x):
    """Even-level Shor' X recursion, R(P(x)), after single-level swap."""
    return shor_r(shor_p(x))


def shor_prime_z(z):
    """Even-level Shor' Z recursion, P(R(z)), after single-level swap."""
    return shor_p(shor_r(z))


def steane_s(x):
    """Steane recursion S(x) = 7*x**3/4 - 3*x**7/4."""
    x = _probability(x)
    return 1.75 * x**3 - 0.75 * x**7


def five_qubit_u(x):
    """Five-qubit symmetric-axis recursion U(x) = 5*x**3/2 - 3*x**5/2."""
    x = _probability(x)
    return 2.5 * x**3 - 1.5 * x**5


def interior_fixed_point(fn, samples=4096):
    """Find the interior unstable fixed point of an increasing recursion.

    The recursion maps the channel eigenvalue x in [0, 1] to the next-level
    eigenvalue.  The fixed points x=0 and x=1 are excluded; the required
    interior root is where fn(x)-x changes from negative to positive.  A
    bracketed bisection then refines it to floating-point resolution.
    """
    if not callable(fn):
        raise TypeError("fn must be callable")
    if not isinstance(samples, int) or samples < 8:
        raise ValueError("samples must be an integer >= 8")

    lo = 1.0 / samples
    prev = fn(lo) - lo
    for index in range(2, samples):
        hi = index / samples
        cur = fn(hi) - hi
        if cur == 0.0 and prev < 0.0:
            root = hi
            break
        if prev < 0.0 < cur:
            a, b = lo, hi
            for _ in range(100):
                mid = (a + b) / 2.0
                if mid == a or mid == b:
                    break
                value = fn(mid) - mid
                if value == 0.0:
                    a = b = mid
                    break
                if value < 0.0:
                    a = mid
                else:
                    b = mid
            root = (a + b) / 2.0
            break
        lo = hi
        prev = cur
    else:
        raise ValueError("no interior unstable fixed point found")

    if not 0.0 < root < 1.0:
        raise ValueError("fixed point is not strictly inside (0, 1)")
    if abs(fn(root) - root) > 1e-10:
        raise ValueError("fixed-point residual is too large")
    return root


def fixed_point_and_gamma(fn):
    """Return (x_star, gamma*t*) with x_star = exp(-gamma*t*)."""
    root = interior_fixed_point(fn)
    return root, -math.log(root)


def p_threshold_from_gamma(gamma_t):
    """Convert gamma*t to total error p = 3*(1 - exp(-gamma*t))/4."""
    if not isinstance(gamma_t, (int, float)) or not math.isfinite(gamma_t):
        raise ValueError("gamma*t must be finite")
    if gamma_t < 0.0:
        raise ValueError("gamma*t must be nonnegative")
    return 0.75 * (1.0 - math.exp(-gamma_t))


def x_to_p(x):
    """Convert a channel eigenvalue x to total depolarizing error p."""
    x = _probability(x)
    return 0.75 * (1.0 - x)


CODE_SPECS = (
    {
        "id": "shor",
        "label": "Shor",
        "axes": (("X/Y", shor_p), ("Z", shor_r)),
        "coefficient": 16.0,
    },
    {
        "id": "shor_prime",
        "label": "Shor′",
        "axes": (("X/Y", shor_prime_xy), ("Z", shor_prime_z)),
        "coefficient": 16.0,
    },
    {
        "id": "steane",
        "label": "Steane",
        "axes": (("XYZ", steane_s),),
        "coefficient": 49.0 / 3.0,
    },
    {
        "id": "five_qubit",
        "label": "五比特",
        "axes": (("XYZ", five_qubit_u),),
        "coefficient": 10.0,
    },
)

GAMMA_PAPER = {
    ("shor", "X/Y"): 0.1050,
    ("shor", "Z"): 0.3151,
    ("shor_prime", "X/Y"): 0.1618,
    ("shor_prime", "Z"): 0.2150,
    ("steane", "XYZ"): 0.1383,
    ("five_qubit", "XYZ"): 0.2027,
}

THRESHOLD_PAPER = {
    "shor": 0.0748,
    "shor_prime": 0.1121,
    "steane": 0.0969,
    "five_qubit": 0.1376,
}

LOW_ORDER_THRESHOLD_PAPER = {
    "shor": 0.0625,
    "shor_prime": 0.0625,
    "steane": 0.0612,
    "five_qubit": 0.1,
}

UNDERESTIMATE_PAPER = {
    "shor": 16.0,
    "shor_prime": 44.0,
    "steane": 37.0,
    "five_qubit": 27.0,
}


def _comparison(condition, paper, calculated, tolerance, group, source, metric, units):
    delta = calculated - paper
    return {
        "condition": condition,
        "group": group,
        "source": source,
        "metric": metric,
        "units": units,
        "paper": paper,
        "calculated": calculated,
        "signed_difference": delta,
        "tolerance": tolerance,
        "passed": abs(delta) <= tolerance,
    }


def calculate():
    """Compute all selected comparisons without using reference values."""
    gamma_rows = []
    threshold_rows = []
    low_order_rows = []
    underestimate_rows = []
    derived = []

    for spec in CODE_SPECS:
        code_id = spec["id"]
        label = spec["label"]
        axes = []
        for axis_name, fn in spec["axes"]:
            x_star, gamma_t = fixed_point_and_gamma(fn)
            axes.append(
                {
                    "axis": axis_name,
                    "x_star": x_star,
                    "gamma_t_star": gamma_t,
                }
            )
            if axis_name in ("X/Y", "Z"):
                condition = f"表 I：{label} {axis_name} γt*"
            else:
                condition = f"表 I：{label} γt*"
            gamma_rows.append(
                _comparison(
                    condition=condition,
                    paper=GAMMA_PAPER[(code_id, axis_name)],
                    calculated=gamma_t,
                    tolerance=TOL_FOUR_DECIMAL,
                    group="Table I",
                    source="Table I",
                    metric="gamma_t_star",
                    units="dimensionless",
                )
            )

        earliest = min(axes, key=lambda row: row["gamma_t_star"])
        p_threshold = p_threshold_from_gamma(earliest["gamma_t_star"])
        threshold_rows.append(
            _comparison(
                condition=f"表 I：{label} p_th",
                paper=THRESHOLD_PAPER[code_id],
                calculated=p_threshold,
                tolerance=TOL_FOUR_DECIMAL,
                group="Table I",
                source="Table I",
                metric="threshold",
                units="total_error_probability",
            )
        )

        coefficient = spec["coefficient"]
        baseline_threshold = 1.0 / coefficient
        low_order_rows.append(
            _comparison(
                condition=f"正文：{label} 二阶最低阶阈值",
                paper=LOW_ORDER_THRESHOLD_PAPER[code_id],
                calculated=baseline_threshold,
                tolerance=0.0 if code_id == "five_qubit" else TOL_FOUR_DECIMAL,
                group="body",
                source="in-text lowest-order estimate",
                metric="low_order_threshold",
                units="total_error_probability",
            )
        )
        underestimation = 100.0 * (p_threshold - baseline_threshold) / p_threshold
        underestimate_rows.append(
            _comparison(
                condition=f"正文：{label} 相对精确阈值低估 (%)",
                paper=UNDERESTIMATE_PAPER[code_id],
                calculated=underestimation,
                tolerance=TOL_INTEGER_PERCENT,
                group="body",
                source="in-text lowest-order estimate",
                metric="underestimation_percent",
                units="percent",
            )
        )

        derived.append(
            {
                "code": label,
                "axes": axes,
                "earliest_axis": earliest["axis"],
                "p_threshold": p_threshold,
                "baseline_second_order_coefficient": coefficient,
                "baseline_threshold": baseline_threshold,
                "underestimation_percent": underestimation,
            }
        )

    comparisons = gamma_rows + threshold_rows + low_order_rows + underestimate_rows
    table_i = [row for row in comparisons if row["group"] == "Table I"]
    body = [row for row in comparisons if row["group"] == "body"]
    passed = sum(row["passed"] is True for row in comparisons)

    return {
        "paper": PAPER_ID,
        "source_url": SOURCE_URL,
        "scope": SCOPE_NOTE,
        "full_paper_reproduced": False,
        "model": MODEL,
        "training_steps": 0,
        "method": {
            "recursions": {
                "shor_P": "P(x) = 3*x^3/2 - x^9/2",
                "shor_R": "R(z) = (3*z/2 - z^3/2)^3",
                "shor_prime_xy": "R(P(x)) at even concatenation levels",
                "shor_prime_z": "P(R(z)) at even concatenation levels",
                "steane_S": "S(x) = 7*x^3/4 - 3*x^7/4",
                "five_qubit_U": "U(x) = 5*x^3/2 - 3*x^5/2",
            },
            "fixed_point": (
                "Interior unstable fixed point of f(x)=x in (0,1); "
                "gamma*t* = -ln(x*)."
            ),
            "threshold": (
                "Earliest failing axis minimizes gamma*t*: "
                "p_th = 3*(1 - exp(-min(gamma*t*)))/4."
            ),
            "Y_axis": (
                "For Shor and Shor', complete positivity makes Y take the X "
                "threshold, so X and Y are reported together."
            ),
            "baseline": (
                "Second-order uncorrectable probability p_L ~ c*p^2; setting "
                "p_L=p gives p_low=1/c. Underestimation (%) = "
                "100*(p_th - p_low)/p_th."
            ),
            "second_order_coefficients": {
                "shor": 16.0,
                "shor_prime": 16.0,
                "steane": "49/3",
                "five_qubit": 10.0,
            },
            "root_bracket_samples": 4096,
            "root_bisection_iterations": 100,
        },
        "tolerances": {
            "four_decimal": TOL_FOUR_DECIMAL,
            "integer_percent": TOL_INTEGER_PERCENT,
        },
        "summary": {
            "comparisons": len(comparisons),
            "passed": passed,
            "failed": len(comparisons) - passed,
            "table_i_total": len(table_i),
            "table_i_passed": sum(row["passed"] is True for row in table_i),
            "body_total": len(body),
            "body_passed": sum(row["passed"] is True for row in body),
        },
        "derived": derived,
        "comparisons": comparisons,
    }


def write_results(output, result):
    """Write metrics.json at output and comparison.csv beside it.

    If output has no .json suffix it is treated as a directory containing
    metrics.json.  The metrics payload never records the output path.
    """
    output_path = Path(output)
    if output_path.suffix.lower() != ".json":
        output_path = output_path / "metrics.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    comparison_path = output_path.with_name("comparison.csv")

    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    output_path.write_text(payload, encoding="utf-8")

    with comparison_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in result["comparisons"]:
            writer.writerow({field: row[field] for field in CSV_FIELDS})
    return output_path, comparison_path


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Compute Rahn-Doherty-Mabuchi concatenated-code thresholds and "
            "write metrics.json plus comparison.csv."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help=(
            "Path for metrics.json. comparison.csv is written in the same "
            "directory. A non-.json path is treated as a directory."
        ),
    )
    args = parser.parse_args(argv)

    result = calculate()
    metrics_path, comparison_path = write_results(args.output, result)
    summary = result["summary"]
    print(
        f"wrote {metrics_path.as_posix()} and {comparison_path.as_posix()} "
        f"({summary['passed']}/{summary['comparisons']} comparisons passed)"
    )
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
