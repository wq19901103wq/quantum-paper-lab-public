"""Fig. 3 caption crossings and finite-range optimality, without sampling.

Only the qX=qZ crossings are checked.  The three archived roots are inputs;
Table VI, Table IV and non-crossing curves are not recalculated.
"""

import argparse
import csv
import json
import math
from pathlib import Path

import fern_geometry as geometry
import fern_independent as independent
import fern_whaley as whaley


PAPER_SOURCE = "Fig. 3 caption, arXiv:0708.1597v3 p.8"
PAPER_URL = "https://arxiv.org/pdf/0708.1597v3#page=8"
TOLERANCE_PERCENT = 5e-9
SIDE_OFFSET = 1e-7
SHORT_LIMIT = 50
SINGLE_LIMIT = 1500
CONCATENATED_INNER_LIMIT = 8
CONCATENATED_OUTER_LIMIT = 219
SCAN_ENTROPY_TOLERANCE = 1e-8
ARCHIVE_RELATIVE = "results/fern-independent-20261217/metrics.json"
ARCHIVE = Path(__file__).resolve().parents[1] / ARCHIVE_RELATIVE
PAPER = {
    "direct_hashing": 11.00278644,
    "single": 11.21074102,
    "concatenated": 11.27458434,
}


def archived_roots(path=ARCHIVE):
    """Read only the three reused roots, never the old out-of-range winner."""
    with Path(path).open() as stream:
        archive = json.load(stream)
    wanted = {(1, 1): "direct_hashing", (1, 7): "single",
              (5, 77): "concatenated"}
    roots = {}
    for row in archive["comparisons"]:
        key = (row["n1"], row["n2"])
        if key in wanted:
            roots[wanted[key]] = row["calculated_p"]
    if set(roots) != set(wanted.values()):
        raise ValueError("archived direct, 1-in-7 and 5-in-77 roots are required")
    return roots


def single_tail(x, best):
    """Cover n=51..1500 with the same rigorous logarithmic bounds as geometry."""
    log_h = math.log(-x * math.log2(x) - (1 - x) * math.log2(1 - x))
    minimum = math.inf
    argmin = None
    endpoint = None
    for n in range(SHORT_LIMIT + 1, SINGLE_LIMIT + 1):
        w = n // 2
        log_lower = (math.log(math.comb(n, w)) + w * math.log(x)
                     + (n - w) * math.log1p(-x))
        if n % 2:
            log_lower += log_h
        log_upper = 2 * n * math.log1p(-2 * best)
        margin = log_lower - log_upper
        if margin <= 0:
            raise ArithmeticError(f"single-code central bound fails at n={n}")
        if margin < minimum:
            minimum, argmin = margin, n
        if n == SINGLE_LIMIT:
            endpoint = dict(n=n, log_entropy_lower_bound=log_lower,
                            log_phase_information_upper_bound=log_upper,
                            log_margin=margin)
    return dict(interval=[SHORT_LIMIT + 1, SINGLE_LIMIT],
                codes_evaluated=SINGLE_LIMIT - SHORT_LIMIT,
                minimum_log_margin=minimum, minimum_at_n=argmin,
                endpoint_1500=endpoint,
                rule=("log central complementary-branch H(bit|syndrome) lower bound "
                      "minus log((1-2*best)^(2n)); positivity excludes every code"))


def single_optimum_at_root(x):
    """Root only the 50 short codes; bound all remaining 1450 codes."""
    candidates = []
    for n in range(1, SHORT_LIMIT + 1):
        candidates.append((geometry.boundary(x, n, 1), n))
    best, best_n = max(candidates)
    other = max(value for value, n in candidates if n != best_n)
    tail = single_tail(x, best)
    return dict(best_boundary=best, best_n=best_n,
                short_codes_evaluated=SHORT_LIMIT,
                short_boundary_evaluations=SHORT_LIMIT,
                nearest_other_short_n=max((n for value, n in candidates
                                           if value == other and n != best_n)),
                nearest_other_short_boundary=other,
                nearest_short_boundary_margin=best - other,
                tail=tail)


def concatenated_optimum_at_root(x):
    """Screen all 1752 codes, rooting only those not rigorously excluded."""
    reference = geometry.boundary(x, 5, 77)
    best = (reference, 5, 77)
    boundary_evaluations = 1
    excluded = 0
    minimum_margin = math.inf
    minimum_at = None
    rooted = []
    for n in range(1, CONCATENATED_INNER_LIMIT + 1):
        for m in range(1, CONCATENATED_OUTER_LIMIT + 1):
            if (n, m) == (5, 77):
                continue
            q = (1 - (1 - 2 * best[0]) ** n) / 2
            info, terms, tail = independent.logical_parity_information(
                n, m, x, True, tolerance=SCAN_ENTROPY_TOLERANCE)
            margin = independent.phase_flip_entropy(m, q) - info - tail
            if margin > 0:
                excluded += 1
                if margin < minimum_margin:
                    minimum_margin, minimum_at = margin, [n, m]
                continue
            value = geometry.boundary(x, n, m)
            boundary_evaluations += 1
            rooted.append(dict(code=[n, m], boundary=value,
                               screening_margin_bits=margin,
                               series_terms=terms, series_tail_bound=tail))
            best = max(best, (value, n, m))

    # This Table VI row lies outside the caption range.  Check it only
    # as an extra diagnostic at the fixed 5-in-77 root; never root or select it.
    n, m = 7, 221
    q = (1 - (1 - 2 * reference) ** n) / 2
    info, _, tail = independent.logical_parity_information(
        n, m, x, True, tolerance=SCAN_ENTROPY_TOLERANCE)
    old_margin = independent.phase_flip_entropy(m, q) - info - tail
    out_of_range = dict(code=[7, 221], status="excluded_outside_scan",
                        exclusion_margin_bits=old_margin,
                        series_tail_bound=tail, used_as_candidate=False,
                        root_reused=False)
    if old_margin <= 0:
        raise ArithmeticError("out-of-range 7-in-221 was not strictly excluded")
    return dict(best_boundary=best[0], best_n1=best[1], best_n2=best[2],
                codes_evaluated=CONCATENATED_INNER_LIMIT * CONCATENATED_OUTER_LIMIT,
                strictly_excluded=excluded,
                boundary_evaluations=boundary_evaluations,
                rooted_candidates=rooted,
                minimum_exclusion_margin_bits=minimum_margin,
                minimum_exclusion_at=minimum_at,
                out_of_range_table_row=out_of_range,
                scan_entropy_tolerance=SCAN_ENTROPY_TOLERANCE,
                rule=("exclude when H_phase - I_approx - tail > 0 at the "
                      "current best boundary; root only unresolved candidates"))


def root_sides(root, kind):
    """Call the archived geometry envelopes immediately below and above p*."""
    envelope = geometry.single_envelope if kind == "single" else geometry.envelope
    rows = []
    for label, x in (("lower", root - SIDE_OFFSET),
                     ("upper", root + SIDE_OFFSET)):
        value, n1, n2 = envelope(x)
        rows.append(dict(side=label, fixed_p=x, envelope_boundary=value,
                         boundary_minus_fixed=value - x, n1=n1, n2=n2))
    lower, upper = rows
    expected = (7, 1) if kind == "single" else (5, 77)
    if (lower["n1"], lower["n2"]) != expected:
        raise ArithmeticError("selected code changed below its candidate root")
    if not lower["boundary_minus_fixed"] > 0:
        raise ArithmeticError("selected code is not feasible below the root")
    if not upper["boundary_minus_fixed"] < 0:
        raise ArithmeticError("some code remains feasible above the root")
    return dict(offset_probability=SIDE_OFFSET, points=rows,
                lower_selected_code_feasible=True,
                upper_all_codes_infeasible=True)


def comparison_row(method, paper, calculated, role, **extra):
    percent = 100 * calculated
    delta = percent - paper
    row = dict(method=method, role=role, source=PAPER_SOURCE,
               paper_percent=paper, calculated_p=calculated,
               calculated_percent=percent,
               delta_percentage_points=delta,
               tolerance_percentage_points=TOLERANCE_PERCENT,
               passed=abs(delta) <= TOLERANCE_PERCENT,
               conclusion="达标" if abs(delta) <= TOLERANCE_PERCENT else "超差",
               counted_as_fig3_crossing=role == "fig3_intersection")
    row.update(extra)
    return row


def small_scale_cross_check(single_root):
    cases = []
    for n1, n2 in ((1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (3, 2)):
        for p in (0.11, 0.2):
            accelerated = independent.logical_conditional_entropy(n1, n2, p)
            finite = independent.finite_entropy(n1, n2, p)
            cases.append(dict(n1=n1, n2=n2, p=p,
                              absolute_difference=abs(accelerated - finite)))
    single = []
    for n in range(1, 10):
        a = independent.logical_conditional_entropy(1, n, single_root)
        b = whaley.average_conditional_entropy(n, 1, single_root)
        single.append(dict(n=n, absolute_difference=abs(a - b)))
    return dict(finite_cases=cases, single_layer_cases=single,
                max_absolute_difference=max(
                    [r["absolute_difference"] for r in cases + single]))


def calculate():
    roots = archived_roots()
    single_root = roots["single"]
    concatenated_root = roots["concatenated"]
    single = single_optimum_at_root(single_root)
    concatenated = concatenated_optimum_at_root(concatenated_root)
    for scan, root in ((single, single_root), (concatenated, concatenated_root)):
        if not math.isclose(scan["best_boundary"], root, rel_tol=0, abs_tol=1e-14):
            raise ArithmeticError("archived root is off the diagonal envelope")
    if single["best_n"] != 7:
        raise ArithmeticError("single-layer optimum is not n=7")
    if (concatenated["best_n1"], concatenated["best_n2"]) != (5, 77):
        raise ArithmeticError("concatenated optimum is not 5-in-77")
    single_sides = root_sides(single_root, "single")
    concatenated_sides = root_sides(concatenated_root, "concatenated")
    single_residual = independent.logical_residual(1, 7, single_root, details=True)
    concatenated_residual = independent.logical_residual(
        5, 77, concatenated_root, details=True)
    rows = [
        comparison_row("direct_hashing", PAPER["direct_hashing"],
                       roots["direct_hashing"], "reference_only", n=1,
                       source=("Table VI independent-noise paragraph, "
                               "arXiv:0708.1597v3 p.6 (reference only)"),
                       optimal_length_matches=True,
                       mirror="not applicable; not a crossing in this run"),
        comparison_row("bit_flip_and_phase_flip", PAPER["single"], single_root,
                       "fig3_intersection", n=7, archived_n1=1, archived_n2=7,
                       optimal_length_matches=single["best_n"] == 7,
                       mirror="X/Z exchange makes the two directions identical"),
        comparison_row("bit_in_phase_and_phase_in_bit", PAPER["concatenated"],
                       concatenated_root, "fig3_intersection", n1=5, n2=77,
                       optimal_length_matches=(concatenated["best_n1"],
                                               concatenated["best_n2"]) == (5, 77),
                       mirror="swap X and Z at both layers, keeping their lengths in order"),
    ]
    crossing_rows = [r for r in rows if r["counted_as_fig3_crossing"]]
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="arXiv:0708.1597v3", source_url=PAPER_URL,
        scope="Fig. 3 caption: two diagonal coding intersections and finite-range optimality",
        source_run="qec-fern-independent", archived_metrics=ARCHIVE_RELATIVE,
        model=("qX=qZ=p; (pX,pY,pZ)=(p-p^2,p^2,p-p^2); "
               "all syndromes retained; H(X,Z|S)=1"),
        units="thresholds in percent; signed differences in percentage points",
        tolerance_percentage_points=TOLERANCE_PERCENT,
        training_steps=0, sampling_shots=0, monte_carlo_rows=0,
        comparisons=rows, comparison_count=len(rows), crossing_count=2,
        crossings_passed=sum(r["passed"] for r in crossing_rows),
        crossing_reproduced=all(r["passed"] and r["optimal_length_matches"]
                                for r in crossing_rows),
        paper_reproduced=False, full_figure_reproduced=False,
        table_VI_recomputed=False, table_IV_recomputed=False,
        symmetry=("X/Z exchange maps bit to phase flip; with both layer bases exchanged "
                  "it maps bit-in-phase to phase-in-bit; diagonal roots are identical"),
        optimality=dict(
            selection="highest unrounded boundary/root within exactly the caption limits",
            single=dict(interval=[1, SINGLE_LIMIT], codes_evaluated=SINGLE_LIMIT,
                        optimum=single, root_sides=single_sides,
                        root_residual_bits=single_residual["residual"],
                        root_series_tail_bound=single_residual["tail_bound"]),
            concatenated=dict(interval=dict(n1=[1, 8], n2=[1, 219]),
                              optimum=concatenated, root_sides=concatenated_sides,
                              root_residual_bits=concatenated_residual["residual"],
                              root_series_tail_bound=concatenated_residual["tail_bound"])),
        small_scale_cross_check=small_scale_cross_check(single_root),
        limitations=("Only two diagonal intersections and the stated finite integer "
                     "ranges; no complete curves, figure, Table VI, Table IV or whole paper"),
    )


CSV_FIELDS = ("method", "role", "n", "n1", "n2", "paper_percent",
              "calculated_percent", "delta_percentage_points",
              "tolerance_percentage_points", "passed", "optimal_length_matches",
              "counted_as_fig3_crossing", "mirror", "source")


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
    print(json.dumps(dict(crossings_passed=result["crossings_passed"],
                          crossing_count=result["crossing_count"],
                          single_best_n=result["optimality"]["single"]["optimum"]["best_n"],
                          concatenated_best=[result["optimality"]["concatenated"]["optimum"]["best_n1"],
                                             result["optimality"]["concatenated"]["optimum"]["best_n2"]]),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
