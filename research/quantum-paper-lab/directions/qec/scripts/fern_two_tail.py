"""Extended Fern--Whaley two-Pauli outer-length scan, using local stable routines."""

import argparse
import csv
import json
from pathlib import Path

import fern_two_pauli as base
import fern_whaley as fw


FIRST_N2 = 1
LAST_N2 = 512
RESIDUAL_LIMIT = 2e-12
SCAN_STEP = 0.01
SCAN_CUTOFF = 32.0
TABLE_LIMIT_PP = 5e-9


def stable_residual(n2, p, details=False):
    hx = base.x_conditional_entropy(
        n2, p, step=SCAN_STEP, cutoff=SCAN_CUTOFF, details=True
    )
    iz = base.z_parity_information(n2, p, details=True)
    residual = hx["entropy"] - iz["information"]
    if not details:
        return residual
    return {
        "residual": residual,
        "entropy": 1 + residual,
        "hx": hx["entropy"],
        "hz": 1 - iz["information"],
        "parity_information": iz["information"],
        "series_terms": iz["series_terms"],
        "series_tail_bound": iz["tail_bound"],
        "integral_truncation_bound": hx["truncation_bound"],
    }


TABLE_ROWS = (
    ("direct_hashing", 1, 1, 11.35460976),
    ("single_layer_5", 5, 1, 11.33392680),
    ("5_in_74", 5, 74, 11.39425214),
)


def accelerated_threshold(n2):
    """Bracketed Illinois false position; retain the fixed low-noise bracket."""
    lo, hi = base.ROOT_BRACKET
    flo = stable_residual(n2, lo)
    fhi = stable_residual(n2, hi)
    if not flo < 0 < fhi:
        raise ValueError(f"root not bracketed for n2={n2}: {flo}, {fhi}")
    for _ in range(80):
        candidate = (lo * fhi - hi * flo) / (fhi - flo)
        width = hi - lo
        if not lo + 0.1 * width < candidate < hi - 0.1 * width:
            candidate = (lo + hi) / 2
        residual = stable_residual(n2, candidate)
        if abs(residual) <= 2e-15:
            return candidate
        if residual < 0:
            lo, flo = candidate, residual
            fhi *= 0.5
        else:
            hi, fhi = candidate, residual
            flo *= 0.5
    raise ArithmeticError(f"root did not converge for n2={n2}")


def root_record(n2):
    p = accelerated_threshold(n2)
    details = stable_residual(n2, p, details=True)
    return {
        "n2": n2,
        "p": p,
        "percent": 100.0 * p,
        "logical_residual_bits": details["residual"],
        "residual_passed": abs(details["residual"]) <= RESIDUAL_LIMIT,
        "series_terms": details["series_terms"],
        "series_tail_bound_bits": details["series_tail_bound"],
        "integral_truncation_bound_bits": details["integral_truncation_bound"],
    }


def suspicious_indices(records):
    values = [row["p"] for row in records]
    peaks = {
        i
        for i in range(1, len(values) - 1)
        if values[i] >= values[i - 1] and values[i] >= values[i + 1]
    }
    top = max(values)
    near_top = {i for i, value in enumerate(values) if top - value <= 1e-6}
    explicit = {n - FIRST_N2 for n in (73, 74, 75) if FIRST_N2 <= n <= LAST_N2}
    return sorted(peaks | near_top | explicit)


def integration_checks(records, indices):
    selected = sorted(set(indices) | {0, 72, 73, 74, len(records) - 1})
    output = []
    for index in selected:
        row = records[index]
        p = row["p"]
        coarse = base.x_conditional_entropy(
            row["n2"], p, step=SCAN_STEP, cutoff=SCAN_CUTOFF, details=True
        )
        fine = base.x_conditional_entropy(
            row["n2"], p, base.FINE_STEP, base.FINE_CUTOFF, details=True
        )
        difference = abs(fine["entropy"] - coarse["entropy"])
        output.append(
            {
                "n2": row["n2"],
                "p": p,
                "production_hx_bits": coarse["entropy"],
                "fine_hx_bits": fine["entropy"],
                "absolute_difference_bits": difference,
                "production_truncation_bound_bits": coarse["truncation_bound"],
                "fine_truncation_bound_bits": fine["truncation_bound"],
                "passed": difference <= base.SENSITIVITY_LIMIT,
            }
        )
    return output


def calculate():
    roots = [root_record(n) for n in range(FIRST_N2, LAST_N2 + 1)]
    if not all(row["residual_passed"] for row in roots):
        failed = [row["n2"] for row in roots if not row["residual_passed"]]
        raise ArithmeticError(f"logical_residual screening failed at {failed}")

    candidate_indices = suspicious_indices(roots)
    checks = integration_checks(roots, candidate_indices)
    if not all(row["passed"] for row in checks):
        raise ArithmeticError("integration sensitivity exceeded fixed limit")

    # Independent exhaustive syndrome entropy is restricted to small codes.
    small_check = base.small_scale_cross_check()
    if small_check["max_absolute_difference"] > RESIDUAL_LIMIT:
        raise ArithmeticError("small-code finite entropy cross-check failed")

    maximum = max(row["p"] for row in roots)
    winners = [row for row in roots if row["p"] == maximum]
    # Compare all lengths at the same unrounded noise level on the original,
    # finer grid. Small entropy residuals at separate roots alone do not rank them.
    for row in roots:
        probe = base.logical_residual(row["n2"], maximum, details=True)
        row["residual_at_best_bits"] = probe["residual"]
        row["series_tail_at_best_bits"] = probe["series_tail_bound"]
        if (
            row["p"] < maximum
            and probe["residual"] <= probe["series_tail_bound"] + RESIDUAL_LIMIT
        ):
            raise ArithmeticError(f"unresolved ranking at n2={row['n2']}")
    comparisons = []
    direct = fw.finite_threshold(1, 2)
    single = fw.finite_threshold(5, 2)
    for name, n1, n2, paper_percent in TABLE_ROWS:
        calculated_percent = (
            direct
            if name == "direct_hashing"
            else single
            if name == "single_layer_5"
            else roots[74 - FIRST_N2]["percent"]
        )
        delta = calculated_percent - paper_percent
        comparisons.append(
            {
                "kind": "table_VII",
                "method": name,
                "n1": n1,
                "n2": n2,
                "paper_percent": paper_percent,
                "calculated_percent": calculated_percent,
                "delta_percentage_points": delta,
                "tolerance_percentage_points": TABLE_LIMIT_PP,
                "passed": abs(delta) <= TABLE_LIMIT_PP,
                "conclusion": "达标" if abs(delta) <= TABLE_LIMIT_PP else "超差",
                "source": "Table VII 双 Pauli column, arXiv:0708.1597v3 p.7",
            }
        )
    for row in roots:
        comparisons.append(
            {
                "kind": "outer_length_scan",
                "method": f"5_in_{row['n2']}",
                "n1": 5,
                "n2": row["n2"],
                "paper_percent": None,
                "calculated_percent": row["percent"],
                "delta_percentage_points": None,
                "tolerance_percentage_points": None,
                "passed": row["residual_passed"],
                "conclusion": "残差通过" if row["residual_passed"] else "残差超限",
                "source": "local extension; no paper pointwise target",
            }
        )

    selected = [roots[i] for i in candidate_indices]
    table = comparisons[:3]
    return {
        "paper": "Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        "paper_version": "arXiv:0708.1597v3",
        "source_url": "https://arxiv.org/pdf/0708.1597v3#page=7",
        "scope": "Table VII 5 in 74 two-Pauli entry; independent integer outer lengths n2=1..512",
        "model": "iid channel (pI,pX,pY,pZ)=(1-2p,p,0,p), five-bit bit-flip inner code followed by n2 phase-flip outer code; all syndromes retained",
        "primary_metric": "physical p at syndrome-averaged logical conditional entropy H(X,Z|S)=1 bit",
        "baseline": "Table VII direct hashing and single-layer five-bit rows; the extended scan compares outer lengths only",
        "scan_range": [FIRST_N2, LAST_N2],
        "selection_rule": "maximum unrounded root over every integer n2 in the stated range",
        "winner_n2": [row["n2"] for row in winners],
        "winner_p": maximum,
        "winner_percent": 100.0 * maximum,
        "winner_root_records": winners,
        "all_root_residuals_passed": True,
        "max_absolute_root_residual_bits": max(
            abs(r["logical_residual_bits"]) for r in roots
        ),
        "residual_limit_bits": RESIDUAL_LIMIT,
        "suspect_candidate_n2": [row["n2"] for row in selected],
        "candidate_roots": selected,
        "integration_sensitivity_limit_bits": base.SENSITIVITY_LIMIT,
        "integration_sensitivity": checks,
        "series_tail_limit_bits": base.ENTROPY_TOLERANCE,
        "small_code_finite_entropy_cross_check": small_check,
        "table_tolerance_percentage_points": TABLE_LIMIT_PP,
        "table_comparison_count": len(table),
        "table_comparison_passed": sum(row["passed"] for row in table),
        "table_VII_5_in_74": table[2],
        "training_steps": 0,
        "sampling_shots": 0,
        "monte_carlo_rows": 0,
        "comparisons_count": len(comparisons),
        "scan_count": len(roots),
        "paper_reproduced": False,
        "scope_reproduced": False,
        "table_rows_within_tolerance": all(r["passed"] for r in table),
        "ranking_check_step": base.INTEGRATION_STEP,
        "ranking_check_cutoff": base.INTEGRATION_CUTOFF,
        "comparisons": comparisons,
        "roots": roots,
    }


CSV_FIELDS = (
    "kind",
    "method",
    "n1",
    "n2",
    "paper_percent",
    "calculated_percent",
    "delta_percentage_points",
    "tolerance_percentage_points",
    "passed",
    "conclusion",
    "source",
)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(
            json.dumps(
                result, indent=2, ensure_ascii=False, allow_nan=False, sort_keys=True
            )
            + "\n"
        )
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(
            stream, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(
        json.dumps(
            {
                "scan_count": result["scan_count"],
                "winner_n2": result["winner_n2"],
                "winner_percent": result["winner_percent"],
                "max_absolute_root_residual_bits": result[
                    "max_absolute_root_residual_bits"
                ],
                "suspect_candidate_n2": result["suspect_candidate_n2"],
                "table_comparison_passed": result["table_comparison_passed"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
