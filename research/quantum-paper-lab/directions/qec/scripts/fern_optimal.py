"""Fern--Whaley Table IV: optimal concatenated codes under depolarizing noise.

Exact syndrome averages, deterministic bisection and a bounded local search.
Paper values are comparison targets only; no sampling or third-party packages.
"""

import argparse
import csv
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path

import cat_capacity as cat
import fern_depolarizing as depol
import fern_whaley as fw
import smith_smolin


ROOT_BRACKET = (0.06, 0.07)
ROOT_ITERATIONS = 52
ENTROPY_TOLERANCE = 2e-16
SCAN_ENTROPY_TOLERANCE = 1e-8
OUTER_RANGE = range(1, 161)
TABLE_TOLERANCE_PERCENT = 5e-9
BASELINE_PERCENT = 6.30965616
TABLE = (
    (1, 5, 6.34520293),
    (2, 1, 6.28410724),
    (3, 19, 6.36189692),
    (4, 1, 6.32983488),
    (5, 51, 6.37338273),
    (6, 11, 6.34136778),
    (7, 133, 6.36907054),
    (8, 38, 6.34112748),
)
SOURCE = "Table IV, arXiv:0708.1597v3 p.5"
BASELINE_SOURCE = "Table IV caption and Table III, arXiv:0708.1597v3 p.5"


def parity_information(outer, channels, tolerance=ENTROPY_TOLERANCE):
    """Return 1-H(Z|X,S), series length and a rigorous tail upper bound."""
    t, u, d0, d1, nonzero = channels
    b0, b1 = d0 / t, d1 / u
    if outer <= 4:
        # Near-unit biases can make the moment series very slow for a short
        # outer code. Enumerate the independent per-block channels exactly.
        weighted_biases = [(t, b0), (u, b1)] + list(nonzero)
        terms = []
        for indices in itertools.product(range(len(weighted_biases)), repeat=outer):
            probability = math.prod(weighted_biases[i][0] for i in indices)
            bias = math.prod(weighted_biases[i][1] for i in indices)
            if abs(bias) == 1:
                entropy = 0.0
            else:
                log_ratio = math.log1p(bias) - math.log1p(-bias)
                entropy = depol.binary_entropy_log_ratio(log_ratio)
            terms.append(probability * (1 - entropy))
        return math.fsum(terms), 0, 0.0
    terms = []
    for k in range(1, 1000001):
        exponent = 2 * k
        a = t * b0 ** exponent + u * b1 ** exponent
        c = math.fsum(mass * bias ** exponent for mass, bias in nonzero)
        moment = (a + c) ** outer
        terms.append(moment / (math.log(2) * exponent * (exponent - 1)))
        # Even moments do not increase with exponent. Thus all remaining
        # moments are at most this one, and their inverse-linear sum is bounded.
        tail_bound = moment / (2 * math.log(2) * (2 * k - 1))
        if k >= 2 and tail_bound <= tolerance:
            return math.fsum(terms), k, tail_bound
    raise ArithmeticError("logical-parity moment series did not converge")


def logical_residual(inner, outer, p, details=False,
                     tolerance=ENTROPY_TOLERANCE):
    """H(X,Z|S)-1 as H(X|S)-I_parity, without subtracting rounded entropies."""
    if (not isinstance(inner, int) or not isinstance(outer, int)
            or inner < 1 or outer < 1):
        raise ValueError("code lengths must be positive integers")
    if not 0 < 3 * p < 1:
        raise ValueError("0 < 3p < 1 required")
    channels = depol.inner_channels(inner, p)
    hx = depol.x_conditional_entropy(outer, channels)
    information, terms, tail_bound = parity_information(
        outer, channels, tolerance=tolerance)
    residual = hx - information
    if details:
        return dict(residual=residual, entropy=1 + residual, hx=hx,
                    parity_information=information, series_terms=terms,
                    tail_bound=tail_bound)
    return residual


def logical_conditional_entropy(inner, outer, p, details=False):
    """Average H(X,Z|all syndromes); use logical_residual for long-code signs."""
    if details:
        return logical_residual(inner, outer, p, details=True)
    return 1 + logical_residual(inner, outer, p)


@lru_cache(maxsize=256)
def threshold(inner, outer):
    """Bisect the low-noise root on the fixed, paper-independent bracket."""
    lo, hi = ROOT_BRACKET
    flo, fhi = logical_residual(inner, outer, lo), logical_residual(inner, outer, hi)
    if not flo < 0 < fhi:
        raise ValueError(f"root not bracketed for {(inner, outer)}: {flo}, {fhi}")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if logical_residual(inner, outer, mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def direct_hashing_threshold():
    """Reuse the already implemented n=1 direct-hashing calculation."""
    return fw.finite_threshold(1, 0) / 100


def finite_entropy(inner, outer, p):
    """Independent finite syndrome sum for small-code numerical checks."""
    return 1 - inner * outer * cat.two_rate(inner, outer, 1 - 3 * p)


def scan_outer_lengths(inner, table_outer, reference_p):
    """Screen all 160 lengths at p*, then root every possible improver."""
    entries = []
    for outer in OUTER_RANGE:
        approximate = logical_residual(
            inner, outer, reference_p, details=True,
            tolerance=SCAN_ENTROPY_TOLERANCE)
        residual = approximate["residual"]
        tail = approximate["tail_bound"]
        # The true residual is in [residual-tail,residual]. A positive lower
        # endpoint excludes an improver by monotonicity; all others are rooted.
        if outer == table_outer or residual <= tail:
            exact = logical_residual(inner, outer, reference_p, details=True)
            residual = exact["residual"]
            tail = exact["tail_bound"]
            evaluation = "strict"
        else:
            evaluation = "bounded_sign"
        entries.append(dict(
            n2=outer, entropy_at_reference=1 + residual,
            residual_at_reference=residual,
            residual_lower_bound=residual - tail,
            residual_upper_bound=residual,
            reference_evaluation=evaluation,
            root_candidate=residual <= tail or outer == table_outer,
        ))
    candidates = [entry for entry in entries if entry["root_candidate"]]
    for entry in candidates:
        root = threshold(inner, entry["n2"])
        details = logical_residual(inner, entry["n2"], root, details=True)
        entry.update(calculated_p=root, calculated_p_percent=100 * root,
                     entropy_at_root=details["entropy"],
                     residual_at_root=details["residual"],
                     series_terms=details["series_terms"],
                     series_tail_bound=details["tail_bound"])
    if not any(entry["n2"] == table_outer for entry in candidates):
        raise ArithmeticError("table length was lost at the screening boundary")
    best = max(candidates, key=lambda entry: entry["calculated_p"])
    if best["calculated_p"] + 1e-15 < reference_p:
        raise ArithmeticError("screening excluded the reference root")
    return dict(
        n1=inner, table_n2=table_outer,
        reference_p=reference_p, reference_p_percent=100 * reference_p,
        scan_interval=[OUTER_RANGE.start, OUTER_RANGE.stop - 1],
        lengths_evaluated=len(entries), root_candidate_count=len(candidates),
        scan_entropy_tolerance=SCAN_ENTROPY_TOLERANCE,
        final_entropy_tolerance=ENTROPY_TOLERANCE,
        screening_rule=("root when the lower residual bound at p* is nonpositive, "
                        "plus the table length; positive-residual roots are below "
                        "p* by monotonicity"),
        best_n2=best["n2"], best_p=best["calculated_p"],
        best_p_percent=best["calculated_p_percent"],
        best_matches_table=best["n2"] == table_outer,
        local_interval_optimum_only=True, entries=entries,
    )


def comparison_row(inner, outer, paper_percent, calculated_p,
                   source=SOURCE, scan=None):
    calculated_percent = 100 * calculated_p
    delta = calculated_percent - paper_percent
    passed = abs(delta) <= TABLE_TOLERANCE_PERCENT
    row = dict(
        method="direct_hashing" if scan is None else f"{inner}_in_{outer}",
        n1=inner, n2=outer, source=source,
        paper_percent=paper_percent, calculated_p=calculated_p,
        calculated_percent=calculated_percent,
        delta_percentage_points=delta,
        tolerance_percentage_points=TABLE_TOLERANCE_PERCENT,
        passed=passed, conclusion="达标" if passed else "超差",
    )
    if scan is not None:
        row.update(scan_best_n2=scan["best_n2"],
                   scan_best_p=scan["best_p"],
                   scan_best_percent=scan["best_p_percent"],
                   scan_best_matches_table=scan["best_matches_table"])
    return row


def rounding_interval_check(inner, outer, paper_percent):
    """Check residual signs at the endpoints of the printed rounding interval."""
    half_width = TABLE_TOLERANCE_PERCENT / 100
    center = paper_percent / 100
    lo, hi = center - half_width, center + half_width
    low = logical_residual(inner, outer, lo, details=True)
    high = logical_residual(inner, outer, hi, details=True)
    return dict(n1=inner, n2=outer, p_lower=lo, p_upper=hi,
                residual_lower=low["residual"], residual_upper=high["residual"],
                upper_endpoint_tail=high["tail_bound"],
                brackets_root=low["residual"] < 0 < high["residual"] - high["tail_bound"])


def cited_threshold_check():
    """Post-hoc audit of the 3 in 19 citation, outside the Table IV score."""
    root = threshold(3, 19)
    points = []
    for p in (0.0632, 0.06325, 0.0633, 0.0636189692):
        # The cited paper uses total error probability P=3p and rate per qubit.
        block_information = 57 * smith_smolin.concatenated_rate(3, 19, 3*p)
        points.append(dict(p=p, block_information=block_information,
                           entropy=logical_conditional_entropy(3, 19, p)))
    return dict(source="arXiv:0708.1597v3 p.5 text vs quant-ph/0604107v2 p.3",
                local_percent=100*root, prose_percent=6.32, delta_pp=100*root-6.32,
                cited_total=0.19086, local_total=3*root, delta_total=3*root-0.19086,
                points=points)


def small_scale_cross_check():
    cases = []
    for inner, outer in ((1, 1), (1, 2), (1, 3), (1, 5), (2, 1),
                         (2, 2), (3, 1), (3, 2), (3, 3), (4, 1)):
        for p in (0.0637, 0.19):
            accelerated = logical_conditional_entropy(inner, outer, p)
            finite = finite_entropy(inner, outer, p)
            cases.append(dict(n1=inner, n2=outer, p=p,
                              accelerated_entropy=accelerated,
                              finite_entropy=finite,
                              absolute_difference=abs(accelerated - finite)))
    return dict(case_count=len(cases),
                max_absolute_difference=max(x["absolute_difference"] for x in cases),
                cases=cases)


def calculate():
    baseline_root = direct_hashing_threshold()
    comparisons = [comparison_row(1, 1, BASELINE_PERCENT, baseline_root,
                                  source=BASELINE_SOURCE)]
    scans = []
    rounding_checks = []
    for inner, outer, paper_percent in TABLE:
        root = threshold(inner, outer)
        rounding_checks.append(rounding_interval_check(inner, outer, paper_percent))
        scan = scan_outer_lengths(inner, outer, root)
        scans.append(scan)
        comparisons.append(comparison_row(inner, outer, paper_percent, root, scan=scan))
    cross_check = small_scale_cross_check()
    table_rows = comparisons[1:]
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="arXiv:0708.1597v3",
        source_url="https://arxiv.org/pdf/0708.1597v3#page=5",
        scope="Table IV eight rows and its direct-hashing baseline, with separate prose check",
        model=("P(I)=1-3p, P(X)=P(Y)=P(Z)=p; n1 bit-flip inner code followed "
               "by n2 phase-flip outer code; all syndromes retained"),
        metric="physical p (%) where syndrome-averaged H(X,Z|S)=1 bit",
        baseline="unencoded 1 in 1 direct hashing, listed separately",
        units="thresholds and differences in percent/percentage points",
        tolerance_percentage_points=TABLE_TOLERANCE_PERCENT,
        training_steps=0, sampling_shots=0, monte_carlo_rows=0,
        root_bracket=list(ROOT_BRACKET), root_iterations=ROOT_ITERATIONS,
        entropy_series_tolerance=ENTROPY_TOLERANCE,
        outer_scan_interval=[1, 160],
        selection="highest unrounded root; local integer interval only",
        comparison_count=len(comparisons),
        comparisons_passed=sum(row["passed"] for row in comparisons),
        table_cells_passed=sum(row["passed"] for row in table_rows),
        table_reproduced=(all(row["passed"] for row in table_rows)
                          and all(s["best_matches_table"] for s in scans)),
        baseline_passed=comparisons[0]["passed"],
        all_scan_best_match_table=all(s["best_matches_table"] for s in scans),
        all_rounding_intervals_bracket_root=all(x["brackets_root"] for x in rounding_checks),
        paper_reproduced=False,
        comparisons=comparisons, outer_scans=scans,
        rounding_interval_checks=rounding_checks,
        small_scale_cross_check=cross_check,
        citation_check=cited_threshold_check(),
    )


CSV_FIELDS = (
    "method", "n1", "n2", "paper_percent", "calculated_percent",
    "delta_percentage_points", "tolerance_percentage_points", "passed",
    "conclusion", "scan_best_n2", "scan_best_percent",
    "scan_best_matches_table", "source",
)


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                 allow_nan=False, sort_keys=True) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS,
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="metrics.json path; comparison.csv is written beside it")
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    print(json.dumps(dict(
        comparison_count=result["comparison_count"],
        comparisons_passed=result["comparisons_passed"],
        table_cells_passed=result["table_cells_passed"],
        all_scan_best_match_table=result["all_scan_best_match_table"],
        best_n2={row["n1"]: row.get("scan_best_n2")
                 for row in result["comparisons"] if "scan_best_n2" in row},
        paper_reproduced=result["paper_reproduced"],
    ), indent=2))


if __name__ == "__main__":
    main()
