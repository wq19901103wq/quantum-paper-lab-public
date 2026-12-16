"""Fern--Whaley Table VI: independent X/Z noise, exact and unsampled.

Reuse the earlier independent-Pauli finite syndrome distribution and stable
binary-entropy helper.  Paper thresholds are comparison targets, never root
initializers.
"""

import argparse
import csv
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path

import fern_depolarizing as depol
import fern_whaley as fw


ROOT_BRACKET = (0.10, 0.12)
ROOT_ITERATIONS = 52
TABLE_TOLERANCE_PERCENT = 5e-9
ENTROPY_TOLERANCE = 2e-16
SCAN_ENTROPY_TOLERANCE = 1e-8
OUTER_RANGE = range(1, 257)
BASELINE_PERCENT = 11.00278644
TABLE = (
    (1, 7, 11.21074102),
    (2, 1, 11.00278644),
    (3, 25, 11.23097281),
    (4, 1, 11.16162540),
    (5, 77, 11.27458434),
    (6, 12, 11.20118393),
    (7, 221, 11.27420360),
    (8, 52, 11.20675588),
)
SOURCE = "Table VI and independent-noise paragraph, arXiv:0708.1597v3 p.6"


def phase_flip_entropy(outer, q):
    """H(logical outer bit|outer syndrome) for iid phase flips.

    At syndrome distance k the two complementary branches have joint masses
    q^k(1-q)^(outer-k) and q^(outer-k)(1-q)^k.
    """
    terms = []
    for k in range(outer):
        a = q ** k * (1 - q) ** (outer - k)
        b = q ** (outer - k) * (1 - q) ** k
        if a and b:
            entropy = depol.binary_entropy_log_ratio(math.log(a) - math.log(b))
            terms.append(math.comb(outer - 1, k) * (a + b) * entropy)
    return math.fsum(terms)


def logical_parity_information(inner, outer, p, details=False,
                               tolerance=ENTROPY_TOLERANCE):
    """1-H(parity|inner syndromes), as a positive controlled-tail series."""
    flip = [(1 - p) ** (inner - k) * p ** k for k in range(inner + 1)]
    weighted_biases = []
    for w in range(inner):
        mass = flip[w] + flip[inner - w]
        bias = (flip[w] - flip[inner - w]) / mass
        weighted_biases.append((math.comb(inner - 1, w) * mass, bias))
    if outer <= 4:
        information_terms = []
        for indices in itertools.product(range(inner), repeat=outer):
            probability = math.prod(weighted_biases[i][0] for i in indices)
            bias = math.prod(weighted_biases[i][1] for i in indices)
            if abs(bias) == 1:
                entropy = 0.0
            else:
                log_ratio = math.log1p(bias) - math.log1p(-bias)
                entropy = depol.binary_entropy_log_ratio(log_ratio)
            information_terms.append(probability * (1 - entropy))
        information = math.fsum(information_terms)
        return (information, 0, 0.0) if details else information
    terms = []
    for k in range(1, 1000001):
        exponent = 2 * k
        moment_per_block = math.fsum(mass * bias ** exponent
                                     for mass, bias in weighted_biases)
        moment = moment_per_block ** outer
        terms.append(moment / (math.log(2) * exponent * (exponent - 1)))
        # Even moments are nonincreasing; bound every remaining term.
        tail_bound = moment / (2 * math.log(2) * (2 * k - 1))
        if k >= 2 and tail_bound <= tolerance:
            information = math.fsum(terms)
            return (information, k, tail_bound) if details else information
    raise ArithmeticError("logical-parity moment series did not converge")


def logical_residual(inner, outer, p, details=False,
                     tolerance=ENTROPY_TOLERANCE):
    """H(X,Z|S)-1 without rounding a long-code parity entropy to one."""
    if not isinstance(inner, int) or not isinstance(outer, int) or inner < 1 or outer < 1:
        raise ValueError("code lengths must be positive integers")
    if not 0 < p < 0.5:
        raise ValueError("0 < p < 0.5 required")
    q = (1 - (1 - 2 * p) ** inner) / 2
    hz = phase_flip_entropy(outer, q)
    information, terms, tail_bound = logical_parity_information(
        inner, outer, p, details=True, tolerance=tolerance)
    residual = hz - information
    if details:
        return dict(residual=residual, entropy=1 + residual,
                    hx=1 - information, hz=hz,
                    parity_information=information,
                    phase_flip_marginal=q,
                    phase_flip_formula=(1 - (1 - 2 * p) ** inner) / 2,
                    series_terms=terms, tail_bound=tail_bound)
    return residual


def logical_conditional_entropy(inner, outer, p, details=False):
    """Average H(X,Z|all syndromes); use logical_residual for root signs."""
    if details:
        return logical_residual(inner, outer, p, details=True)
    return 1 + logical_residual(inner, outer, p)


@lru_cache(maxsize=32)
def threshold(inner, outer):
    """Bisect H(X,Z|S)-1 on the fixed low-noise bracket."""
    def residual(p):
        return logical_residual(inner, outer, p)

    lo, hi = ROOT_BRACKET
    flo, fhi = residual(lo), residual(hi)
    if not flo < 0 < fhi:
        raise ValueError(f"root not bracketed for {(inner, outer)}: {flo}, {fhi}")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if residual(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def shannon_entropy(probabilities):
    return -math.fsum(x * math.log2(x) for x in probabilities if x > 0)


def finite_entropy(inner, outer, p):
    """Independent finite sum over ordered inner and outer syndromes.

    This does not call the moment series or the accelerated X/Z formulas.
    It is intended only for small codes in the numerical cross-check.
    """
    grouped = fw.flags(inner, 1, p)
    contributions = []
    normalization = []
    for indices in itertools.product(range(inner), repeat=outer):
        multiplicity = math.prod(grouped[i][0] for i in indices)
        channels = []
        for i in indices:
            values = grouped[i][1]
            channels.append((values[0], values[2], values[1], values[3]))
        for bits in itertools.product((0, 1), repeat=outer - 1):
            pattern = (0,) + bits
            values = []
            for logical_x in (0, 1):
                total = contrast = 1.0
                for channel, bit in zip(channels, pattern):
                    a, b = channel[2 * (bit ^ logical_x):2 * (bit ^ logical_x) + 2]
                    total *= a + b
                    contrast *= a - b
                values.extend(((total + contrast) / 2, (total - contrast) / 2))
            syndrome_mass = math.fsum(values)
            normalization.append(multiplicity * syndrome_mass)
            if syndrome_mass:
                contributions.append(multiplicity * syndrome_mass * shannon_entropy(
                    [value / syndrome_mass for value in values]))
    if abs(math.fsum(normalization) - 1) > 2e-12:
        raise ArithmeticError("finite syndrome sum is not normalized")
    return math.fsum(contributions)


def scan_outer_lengths(inner, table_outer, reference_p):
    """Screen all 256 lengths at p*, then root every possible improver."""
    entries = []
    for outer in OUTER_RANGE:
        approximate = logical_residual(
            inner, outer, reference_p, details=True,
            tolerance=SCAN_ENTROPY_TOLERANCE)
        residual = approximate["residual"]
        tail = approximate["tail_bound"]
        # The true residual lies in [residual-tail, residual].  A negative
        # upper endpoint is a certain candidate; a positive lower endpoint
        # is certainly excluded.  Only an ambiguous sign needs full accuracy.
        if outer == table_outer or residual <= tail:
            exact = logical_residual(inner, outer, reference_p, details=True)
            residual = exact["residual"]
            tail = exact["tail_bound"]
            evaluation = "strict"
        else:
            evaluation = "bounded_sign"
        entries.append(dict(n2=outer, entropy_at_reference=1 + residual,
                            residual_at_reference=residual,
                            residual_lower_bound=residual - tail,
                            residual_upper_bound=residual,
                            reference_evaluation=evaluation,
                            root_candidate=residual <= tail or outer == table_outer))
    candidates = [entry for entry in entries if entry["root_candidate"]]
    for entry in candidates:
        root = threshold(inner, entry["n2"])
        details = logical_conditional_entropy(inner, entry["n2"], root, details=True)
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
        screening_rule=("root when the lower residual bound at p* is nonpositive, plus the table length; "
                        "all positive-residual roots are below p* by monotonicity"),
        best_n2=best["n2"], best_p=best["calculated_p"],
        best_p_percent=best["calculated_p_percent"],
        best_matches_table=best["n2"] == table_outer,
        local_interval_optimum_only=True,
        entries=entries,
    )


def comparison_row(inner, outer, paper_percent, calculated_p, scan=None):
    calculated_percent = 100 * calculated_p
    delta = calculated_percent - paper_percent
    row = dict(
        method="direct_hashing" if scan is None else f"{inner}_in_{outer}",
        n1=inner, n2=outer, source=SOURCE,
        paper_percent=paper_percent, calculated_p=calculated_p,
        calculated_percent=calculated_percent,
        delta_percentage_points=delta,
        tolerance_percentage_points=TABLE_TOLERANCE_PERCENT,
        passed=abs(delta) <= TABLE_TOLERANCE_PERCENT,
        conclusion="达标" if abs(delta) <= TABLE_TOLERANCE_PERCENT else "超差",
    )
    if scan is not None:
        row.update(scan_best_n2=scan["best_n2"],
                   scan_best_p=scan["best_p"],
                   scan_best_percent=scan["best_p_percent"],
                   scan_best_matches_table=scan["best_matches_table"])
    return row


def small_scale_cross_check():
    cases = []
    for inner, outer in ((1, 1), (1, 2), (1, 3), (2, 1), (2, 2),
                         (2, 3), (3, 1), (3, 2), (3, 3), (4, 1), (4, 2)):
        for p in (0.11, 0.2):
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
    baseline_root = threshold(1, 1)
    comparisons = [comparison_row(1, 1, BASELINE_PERCENT, baseline_root)]
    scans = []
    for inner, outer, paper_percent in TABLE:
        root = threshold(inner, outer)
        scan = scan_outer_lengths(inner, outer, root)
        scans.append(scan)
        comparisons.append(comparison_row(inner, outer, paper_percent, root, scan))
    cross_check = small_scale_cross_check()
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="arXiv:0708.1597v3",
        source_url="https://arxiv.org/pdf/0708.1597v3#page=6",
        scope="Table VI independent-noise rows and direct-hashing baseline only",
        model=("qX=qZ=p independently; (pX,pY,pZ)=(p-p^2,p^2,p-p^2); "
               "n1 bit-flip inner code followed by n2 phase-flip outer code; "
               "all syndromes retained"),
        metric="physical p (%) where syndrome-averaged H(X,Z|S)=1 bit",
        baseline="unencoded 1 in 1 direct hashing",
        units="thresholds and differences in percent/percentage points",
        tolerance_percentage_points=TABLE_TOLERANCE_PERCENT,
        training_steps=0, sampling_shots=0, monte_carlo_rows=0,
        root_bracket=list(ROOT_BRACKET), root_iterations=ROOT_ITERATIONS,
        entropy_series_tolerance=ENTROPY_TOLERANCE,
        outer_scan_interval=[1, 256],
        selection="highest unrounded root; local integer interval only",
        comparison_count=len(comparisons),
        comparisons_passed=sum(row["passed"] for row in comparisons),
        table_reproduced=(all(row["passed"] for row in comparisons)
                          and all(s["best_matches_table"] for s in scans)),
        paper_reproduced=False,
        all_scan_best_match_table=all(scan["best_matches_table"] for scan in scans),
        comparisons=comparisons, outer_scans=scans,
        small_scale_cross_check=cross_check,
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
        all_scan_best_match_table=result["all_scan_best_match_table"],
        best_n2={row["n1"]: row.get("scan_best_n2")
                 for row in result["comparisons"] if "scan_best_n2" in row},
    ), indent=2))


if __name__ == "__main__":
    main()
