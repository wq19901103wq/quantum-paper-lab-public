"""Analytic long-outer-length tail check for Fern--Whaley Table VI."""

import argparse
import csv
import json
import math
from pathlib import Path

import fern_independent as fi

FIRST_TAIL = 513
FLOAT_GUARD = 2e-12


def reference_bracket(inner, outer, p):
    # Widen the numerical root instead of reconstructing endpoints from
    # its rounded midpoint. Check the sign on both sides including series error.
    lo, hi = p - 1e-11, p + 1e-11
    left = fi.logical_residual(inner, outer, lo, details=True)
    right = fi.logical_residual(inner, outer, hi, details=True)
    if (
        not left["residual"] < -1e-13
        or not right["residual"] - right["tail_bound"] > 1e-13
    ):
        raise ArithmeticError("uncertain reference root signs")
    return lo, hi


def inner_moment(inner, p):
    flips = [(1 - p) ** (inner - k) * p**k for k in range(inner + 1)]
    groups = []
    for weight in range(inner):
        mass = flips[weight] + flips[inner - weight]
        bias = (flips[weight] - flips[inner - weight]) / mass
        groups.append((math.comb(inner - 1, weight) * mass, bias))
    return math.fsum(mass * bias * bias for mass, bias in groups)


def stable_phase_entropy(outer, q):
    """Stable binomial sum; avoids converting huge integer coefficients."""
    logq, log1q = math.log(q), math.log1p(-q)
    terms = []
    for k in range(outer):
        loga = k * logq + (outer - k) * log1q
        logb = (outer - k) * logq + k * log1q
        high, low = max(loga, logb), min(loga, logb)
        logmass = high + math.log1p(math.exp(low - high))
        log_weight = (
            math.lgamma(outer) - math.lgamma(k + 1) - math.lgamma(outer - k) + logmass
        )
        entropy = fi.depol.binary_entropy_log_ratio(loga - logb)
        if entropy:
            terms.append(math.exp(log_weight) * entropy)
    return math.fsum(terms)


def stable_residual(inner, outer, p, tolerance):
    q = (1 - (1 - 2 * p) ** inner) / 2
    information, _, tail_bound = fi.logical_parity_information(
        inner, outer, p, details=True, tolerance=tolerance
    )
    return stable_phase_entropy(outer, q) - information, tail_bound


def central_log_lower(n, q):
    """Log of one central syndrome contribution to phase repetition entropy."""
    m = n // 2
    log_r = math.log(q) + math.log1p(-q)
    if n % 2 == 0:
        return (
            math.lgamma(n)
            - math.lgamma(m + 1)
            - math.lgamma(n - m)
            + math.log(2)
            + m * log_r
        )
    hq = -q * math.log2(q) - (1 - q) * math.log2(1 - q)
    return (
        math.lgamma(n)
        - math.lgamma(m + 1)
        - math.lgamma(n - m)
        + m * log_r
        + math.log(hq)
    )


def same_parity_log_ratio(n, q, moment):
    """log((L[n+2]/A^(n+2))/(L[n]/A^n))."""
    m = n // 2
    coeff_ratio = 2 * (2 * m + 1) / (m + 1)
    return math.log(coeff_ratio) + math.log(q) + math.log1p(-q) - 2 * math.log(moment)


def tail_certificate(inner, p):
    q = (1 - (1 - 2 * p) ** inner) / 2
    moment = inner_moment(inner, p)
    if not 0 < q < 0.5 or not 0 < moment < 1:
        raise ArithmeticError("unexpected channel parameters")
    parity = {}
    for odd in (False, True):
        n = FIRST_TAIL if (FIRST_TAIL % 2 == 1) == odd else FIRST_TAIL + 1
        while True:
            log_ratio = central_log_lower(n, q) - n * math.log(moment)
            step = same_parity_log_ratio(n, q, moment)
            if log_ratio > FLOAT_GUARD and step > FLOAT_GUARD:
                break
            n += 2
            if n > 2_000_000:
                raise ArithmeticError("analytic tail start not found")
        parity["odd" if odd else "even"] = {
            "first_excluded": n,
            "log_lower_over_moment_power": log_ratio,
            "log_same_parity_step_ratio": step,
            "monotone_from_here": True,
        }
    last = max(v["first_excluded"] for v in parity.values()) - 2
    # Fill the finite gap from 513 through the later parity start minus two.
    uncertain = []
    margins = []
    analytic_excluded = []
    finite = []
    for n in range(FIRST_TAIL, last + 1):
        if central_log_lower(n, q) - n * math.log(moment) > FLOAT_GUARD:
            analytic_excluded.append(n)
            continue
        residual, moment_tail = stable_residual(inner, n, p, fi.ENTROPY_TOLERANCE)
        lower = residual - moment_tail
        finite.append(n)
        # Use a scale-relative sign check. The information bound itself can
        # be far smaller than machine epsilon without losing relative precision.
        relative_lower = lower / moment**n
        if relative_lower > 1e-9:
            margins.append(relative_lower)
        else:
            uncertain.append(
                {
                    "n2": n,
                    "residual": residual,
                    "moment_tail_bound": moment_tail,
                    "lower_residual": lower,
                }
            )
    return {
        "n2_from": FIRST_TAIL,
        "moment_A": moment,
        "phase_flip_q": q,
        "parity_tail": parity,
        "finite_gap_checked": [FIRST_TAIL, last] if last >= FIRST_TAIL else [],
        "finite_gap_lengths_evaluated": finite,
        "finite_gap_analytic_excluded": analytic_excluded,
        "minimum_finite_lower_residual_over_moment_power": min(margins, default=None),
        "unresolved_lengths": uncertain,
        "unexcluded_infinite_tail": [],
        "floating_point_guard_in_log_units": FLOAT_GUARD,
    }


def calculate():
    rows = []
    for inner, winner, paper in fi.TABLE:
        p_mid = fi.threshold(inner, winner)
        p_low, p_high = reference_bracket(inner, winner, p_mid)
        rows.append(
            {
                "n1": inner,
                "paper_n2": winner,
                "paper_percent": paper,
                "calculated_percent": 100 * p_mid,
                "delta_percentage_points": 100 * p_mid - paper,
                "tolerance_percentage_points": fi.TABLE_TOLERANCE_PERCENT,
                "paper_value_passed": abs(100 * p_mid - paper)
                <= fi.TABLE_TOLERANCE_PERCENT,
                "reference_root_bracket": [p_low, p_high],
                "tail_at_conservative_root_lower": tail_certificate(inner, p_low),
            }
        )
    return {
        "paper": "Fern and Whaley, arXiv:0708.1597v3, Table VI, p.6",
        "scope": "Only n2 >= 513 for the eight Table VI independent-X/Z optima",
        "metric": "p (%) at syndrome-averaged H(X,Z|S)=1 bit",
        "model": "qX=qZ=p independently; n1 bit-flip inner code and n2 phase-flip outer code; all syndromes retained",
        "baseline_percent": fi.BASELINE_PERCENT,
        "tolerance_percentage_points": fi.TABLE_TOLERANCE_PERCENT,
        "old_scan_repeated": False,
        "tail_bound": "central-term lower bound L_n for H_Z; parity information <= A^n; same-parity ratio monotonic after certified start",
        "floating_point_note": "binary64 with explicit log margin; not a formal directed-rounding proof",
        "all_longer_lengths_excluded_numerically": all(
            not r["tail_at_conservative_root_lower"]["unresolved_lengths"] for r in rows
        ),
        "rows": rows,
    }


def write(output, result):
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    fields = (
        "n1",
        "paper_n2",
        "paper_percent",
        "calculated_percent",
        "delta_percentage_points",
        "tolerance_percentage_points",
        "paper_value_passed",
        "root_lower",
        "root_upper",
        "even_tail_start",
        "odd_tail_start",
        "finite_gap_checked",
        "finite_gap_evaluated_count",
        "finite_gap_excluded_count",
        "unresolved_lengths",
        "unexcluded_infinite_tail",
    )
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["rows"]:
            tail = row["tail_at_conservative_root_lower"]
            writer.writerow(
                {
                    "n1": row["n1"],
                    "paper_n2": row["paper_n2"],
                    "paper_percent": format(row["paper_percent"], ".12f"),
                    "calculated_percent": format(row["calculated_percent"], ".15g"),
                    "delta_percentage_points": format(
                        row["delta_percentage_points"], ".12g"
                    ),
                    "tolerance_percentage_points": row["tolerance_percentage_points"],
                    "paper_value_passed": row["paper_value_passed"],
                    "root_lower": format(row["reference_root_bracket"][0], ".17g"),
                    "root_upper": format(row["reference_root_bracket"][1], ".17g"),
                    "even_tail_start": tail["parity_tail"]["even"]["first_excluded"],
                    "odd_tail_start": tail["parity_tail"]["odd"]["first_excluded"],
                    "finite_gap_checked": json.dumps(tail["finite_gap_checked"]),
                    "finite_gap_evaluated_count": len(
                        tail["finite_gap_lengths_evaluated"]
                    ),
                    "finite_gap_excluded_count": len(
                        tail["finite_gap_lengths_evaluated"]
                    )
                    + len(tail["finite_gap_analytic_excluded"])
                    - len(tail["unresolved_lengths"]),
                    "unresolved_lengths": json.dumps(tail["unresolved_lengths"]),
                    "unexcluded_infinite_tail": json.dumps(
                        tail["unexcluded_infinite_tail"]
                    ),
                }
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = calculate()
    write(args.output, result)
    print(
        json.dumps(
            [
                {
                    "n1": r["n1"],
                    "even_start": r["tail_at_conservative_root_lower"]["parity_tail"][
                        "even"
                    ]["first_excluded"],
                    "odd_start": r["tail_at_conservative_root_lower"]["parity_tail"][
                        "odd"
                    ]["first_excluded"],
                    "unresolved": len(
                        r["tail_at_conservative_root_lower"]["unresolved_lengths"]
                    ),
                }
                for r in result["rows"]
            ]
        )
    )


if __name__ == "__main__":
    main()
