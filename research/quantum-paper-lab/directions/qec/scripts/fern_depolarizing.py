"""Fern--Whaley Fig. 2 and Table V depolarizing thresholds (exact, no sampling).

The logical conditional entropy is evaluated with all syndromes retained.
Only Python's standard library and the repository's exact small-code routines
are used.  Paper numbers are comparison targets, never calculation inputs.
"""

import argparse
import csv
import json
import math
from pathlib import Path

from cat_capacity import cat_flags, single_rate, two_rate
import smith_smolin


ROOT_BRACKET = (0.06, 0.07)
ROOT_ITERATIONS = 44
ENTROPY_TOLERANCE = 2e-16
TABLE_TOLERANCE_PERCENT = 5e-9
TABLE_TOLERANCE_FIDELITY = 5e-9
FIGURE_TOLERANCE = 5.625e-8
TABLE = (
    (1, 1, 6.30965616, 0.81071032),
    (5, 1, 6.34520293, 0.80964391),
    (5, 5, 6.35204743, 0.80943858),
    (5, 16, 6.36255660, 0.80912330),
    (5, 51, 6.37338273, 0.80879852),
)
FIGURE_FIRST_Y = 846
FIGURE_Y_INCREMENTS = (
    272, 259, 245, 232, 220, 208, 196, 185, 173, 162,
    152, 141, 132, 122, 113, 105, 95, 88, 79, 72,
    65, 58, 51, 45, 38, 33, 27, 21, 16, 12,
    6, 2, -2, -7, -11, -14, -18, -22, -25, -28,
    -31, -34, -37, -39, -43, -44, -47, -49, -51, -53,
    -55, -57, -58, -60, -62, -63, -65, -66, -67, -68,
    -70, -71, -71, -73, -73, -75, -75, -76, -77, -77,
    -78, -79, -79, -80, -80, -81, -81, -81, -82, -82,
)

# Supplemental version check. In v2, 0.06365 and 0.06374 map to y=420 and 4872.
V2_Y = (
    472, 774, 1062, 1335, 1594, 1839, 2070, 2288, 2493, 2686,
    2867, 3035, 3193, 3340, 3476, 3601, 3717, 3824, 3921, 4010,
    4090, 4162, 4226, 4283, 4333, 4376, 4412, 4442, 4466, 4484,
    4497, 4504, 4506, 4503, 4496, 4484, 4468, 4448, 4424, 4396,
    4365, 4330, 4292, 4251, 4207, 4160, 4111, 4059, 4004, 3947,
    3888, 3827, 3764, 3699, 3632, 3563, 3493, 3421, 3347, 3273,
    3196, 3119, 3040, 2961, 2880, 2798, 2715, 2631, 2547, 2461,
    2375, 2288, 2201, 2113, 2024, 1935, 1845, 1755, 1664, 1573,
    1481,
)


def figure_vertices():
    """Return the 81 supplied depol.eps vertices, keyed by outer length."""
    if len(FIGURE_Y_INCREMENTS) != 80:
        raise AssertionError("Fig. 2 must have 80 increments")
    vertices = []
    y = FIGURE_FIRST_Y
    for outer in range(20, 101):
        if outer > 20:
            y += FIGURE_Y_INCREMENTS[outer - 21]
        vertices.append((outer, y))
    return vertices


def paper_probability(y):
    """Map a depol.eps ordinate to probability p per nonidentity Pauli."""
    return 0.06365 + (y - 800) * (0.06374 - 0.06365) / 4000


def binary_entropy_log_ratio(log_ratio):
    """H_2(sigmoid(log_ratio)), evaluated without an overflowing exponential."""
    magnitude = abs(log_ratio)
    small = math.exp(-magnitude)
    return (math.log1p(small) + magnitude * small / (1 + small)) / math.log(2)


def inner_channels(inner, p):
    """Return zero-syndrome parameters and nonzero-syndrome bias masses.

    For the zero inner syndrome, t,u are the two outer-bit masses and d0,d1
    are their corresponding Z contrasts.  Each nonzero entry is
    (probability of that syndrome class, conditional Z bias).
    """
    flags = cat_flags(inner, 1 - 3 * p)
    p00, p01, p10, p11 = flags[0][1]
    t, u = p00 + p10, p01 + p11
    d0, d1 = p00 - p10, p01 - p11
    nonzero = []
    for multiplicity, values in flags[1:]:
        # After X/Z exchange, either outer bit has mass values[0]+values[2]
        # and the same conditional Z bias.
        bit_mass = values[0] + values[2]
        contrast = values[0] - values[2]
        nonzero.append((2 * multiplicity * bit_mass, contrast / bit_mass))
    return t, u, d0, d1, tuple(nonzero)


def x_conditional_entropy(outer, channels):
    """H(X|S), averaged over every inner and outer syndrome."""
    t, u, _, _, nonzero = channels
    nonzero_mass = math.fsum(mass for mass, _ in nonzero)
    terms = [nonzero_mass ** outer]  # No informative position: H(X|S)=1.
    ratio = t / u
    log_ratio = math.log(ratio)
    for zeros in range(1, outer + 1):
        class_weight = (math.comb(outer, zeros)
                        * nonzero_mass ** (outer - zeros))
        # Fix the first zero-syndrome position as the outer syndrome reference.
        # k counts outer-bit zeros among the informative positions.
        for k in range(1, zeros + 1):
            a = t ** k * u ** (zeros - k)
            b = t ** (zeros - k) * u ** k
            entropy = binary_entropy_log_ratio((2 * k - zeros) * log_ratio)
            terms.append(class_weight * math.comb(zeros - 1, k - 1)
                         * (a + b) * entropy)
    return math.fsum(terms)


def z_conditional_entropy(outer, channels, tolerance=ENTROPY_TOLERANCE):
    """H(Z|X,S) using even posterior-bias moments and a rigorous tail bound.

    If b is the logical parity bias, 1-h2((1-b)/2) equals
    sum_k b**(2k)/(log(2)*2k*(2k-1)).  Independence conditioned on X,S turns
    the 2k-th moment into (a_2k+c_2k)**m.  Both a_e and c_e are nonincreasing
    for even e, which supplies the stopping bound below.
    """
    t, u, d0, d1, nonzero = channels
    b0, b1 = d0 / t, d1 / u
    terms = []
    for k in range(1, 1000001):
        exponent = 2 * k
        a = t * b0 ** exponent + u * b1 ** exponent
        c = math.fsum(mass * bias ** exponent for mass, bias in nonzero)
        moment = (a + c) ** outer
        terms.append(moment / (math.log(2) * exponent * (exponent - 1)))
        # Future moments are at most the current one, and
        # sum_{j>k} 1/(2j*(2j-1)) <= 1/(2*(2k-1)).
        tail_bound = moment / (2 * math.log(2) * (2 * k - 1))
        if k >= 2 and tail_bound <= tolerance:
            # The series evaluates 1-h2((1-b)/2), not h2 itself.
            return 1 - math.fsum(terms), k, tail_bound
    raise ArithmeticError("posterior-bias series did not converge")


def logical_conditional_entropy(inner, outer, p, details=False):
    """Average H(X,Z|all syndromes), via H(X|S)+H(Z|X,S)."""
    if inner < 1 or outer < 1 or not 0 < 3 * p < 1:
        raise ValueError("positive code sizes and 0 < 3p < 1 required")
    channels = inner_channels(inner, p)
    hx = x_conditional_entropy(outer, channels)
    hz, series_terms, tail_bound = z_conditional_entropy(outer, channels)
    value = hx + hz
    if details:
        return dict(entropy=value, hx=hx, hz=hz,
                    series_terms=series_terms, tail_bound=tail_bound)
    return value


def decomposed_rate(inner, outer, p):
    return ((1 - logical_conditional_entropy(inner, outer, p))
            / (inner * outer))


def threshold(inner, outer, direct=False):
    """Bisect the zero-rate point in p=.06..07 without paper initializers."""
    if direct:
        if outer != 1:
            rate = lambda p: two_rate(inner, outer, 1 - 3 * p)
        else:
            rate = lambda p: single_rate(inner, 1 - 3 * p)
    else:
        rate = lambda p: decomposed_rate(inner, outer, p)
    lo, hi = ROOT_BRACKET
    flo, fhi = rate(lo), rate(hi)
    if not flo > 0 > fhi:
        raise ValueError(f"root not bracketed for {(inner, outer)}: {flo}, {fhi}")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if rate(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def comparison_row(inner, outer, paper_p, tolerance, source, kind, calculated_p,
                   tolerance_f=None, **extra):
    paper_f = extra.get("table_F", 1 - 3 * paper_p)
    calculated_f = 1 - 3 * calculated_p
    row = dict(
        method=f"{inner}_in_{outer}" if kind == "table_V" else f"fig2_m_{outer}",
        kind=kind, inner=inner, outer=outer,
        paper_p=paper_p, calculated_p=calculated_p,
        delta_p=calculated_p - paper_p,
        paper_p_percent=extra.get("table_p_percent", 100 * paper_p),
        calculated_p_percent=100 * calculated_p,
        delta_p_percent=100 * calculated_p - extra.get("table_p_percent", 100 * paper_p),
        paper_F=paper_f, calculated_F=calculated_f,
        delta_F=calculated_f - paper_f,
        tolerance_p=tolerance, tolerance_p_percent=100 * tolerance,
        tolerance_F=3 * tolerance if tolerance_f is None else tolerance_f,
        passed=abs(calculated_p - paper_p) <= tolerance,
        source=source, **extra,
    )
    return row


def small_scale_cross_check():
    """Compare the entropy decomposition with two independent exact routines."""
    differences_smith = []
    differences_direct = []
    cases = []
    for inner, outer in ((1, 1), (3, 1), (3, 2), (3, 3),
                         (5, 1), (5, 2), (5, 3)):
        for p in (0.0637, 0.19):
            calculated = decomposed_rate(inner, outer, p)
            # smith_smolin parameterizes P(I)=1-p, unlike this script's 1-3p.
            smith = smith_smolin.concatenated_rate(inner, outer, 3 * p)
            direct = two_rate(inner, outer, 1 - 3 * p)
            differences_smith.append(abs(calculated - smith))
            differences_direct.append(abs(calculated - direct))
            cases.append(dict(inner=inner, outer=outer, p=p,
                              decomposed_rate=calculated,
                              smith_smolin_rate=smith,
                              direct_rate=direct))
    return dict(case_count=len(cases),
                max_absolute_difference_smith_smolin=max(differences_smith),
                max_absolute_difference_direct=max(differences_direct),
                cases=cases)


def calculate():
    roots = {}
    rows = []
    for inner, outer, paper_percent, paper_f in TABLE:
        # The direct ordered-syndrome implementation is faster for tiny m and
        # independently anchors the accelerated large-m calculation.
        root = threshold(inner, outer, direct=outer <= 5)
        roots[inner, outer] = root
        row = comparison_row(
            inner, outer, paper_percent / 100, TABLE_TOLERANCE_PERCENT / 100,
            "Table V, first five exact rows", "table_V", root,
            tolerance_f=TABLE_TOLERANCE_FIDELITY,
            table_p_percent=paper_percent, table_F=paper_f,
            table_p_passed=abs(100 * root - paper_percent) <= TABLE_TOLERANCE_PERCENT,
            table_F_passed=abs((1 - 3 * root) - paper_f) <= TABLE_TOLERANCE_FIDELITY,
            calculation_method="direct_exact" if outer <= 5 else "posterior_bias_moments",
        )
        row["passed"] = row["table_p_passed"] and row["table_F_passed"]
        rows.append(row)

    for outer, y in figure_vertices():
        if (5, outer) not in roots:
            roots[5, outer] = threshold(5, outer)
        root = roots[5, outer]
        paper_p = paper_probability(y)
        y2 = V2_Y[outer - 20]
        p2 = 0.06365 + (y2 - 420) * 0.00009 / 4452
        rows.append(comparison_row(
            5, outer, paper_p, FIGURE_TOLERANCE,
            "Fig. 2 depol.eps integer-y vertex", "figure_2", root,
            figure_y=y, v2_y=y2, v2_p=p2, v2_minus_v3=p2 - paper_p,
            entropy=logical_conditional_entropy(5, outer, root, details=True),
        ))

    figure_rows = [row for row in rows if row["kind"] == "figure_2"]
    table_rows = [row for row in rows if row["kind"] == "table_V"]
    best = max(figure_rows, key=lambda row: row["calculated_p"])
    # Check the extrema and tails using the older, finite enumeration.
    checks = []
    for m in (20, 25, 51, 52, 91, 100):
        row = figure_rows[m - 20]
        def information(p):
            return 5*m*smith_smolin.concatenated_rate(5, m, 3*p)
        checks.append(dict(m=m, at_root=information(row["calculated_p"]),
                           at_figure=information(row["paper_p"])))
        smith_smolin.layout.cache_clear()
    cross_check = small_scale_cross_check()
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="0708.1597v3",
        source_url="https://arxiv.org/pdf/0708.1597v3#page=5",
        scope="Table V first five exact rows and all 81 Fig. 2 vertices (m=20..100)",
        model="P(I)=1-3p, P(X)=P(Y)=P(Z)=p; five-bit-flip inner code; X/Z exchange; m-phase-flip outer code; all syndromes retained",
        units="p per nonidentity Pauli; total error probability 3p; F=1-3p; entropy in bits per concatenated block",
        metric="average logical conditional entropy H(X,Z|all syndromes)=1",
        training_steps=0, sampling_shots=0, monte_carlo_rows=0,
        root_bracket=list(ROOT_BRACKET), root_iterations=ROOT_ITERATIONS,
        entropy_series_tolerance=ENTROPY_TOLERANCE,
        table_tolerance_p_percentage_points=TABLE_TOLERANCE_PERCENT,
        table_tolerance_F=TABLE_TOLERANCE_FIDELITY,
        figure_tolerance_p=FIGURE_TOLERANCE,
        table_count=len(table_rows),
        table_passed=sum(row["passed"] for row in table_rows),
        figure_vertex_count=len(figure_rows),
        figure_vertices_passed=sum(row["passed"] for row in figure_rows),
        comparison_count=len(rows),
        comparisons_passed=sum(row["passed"] for row in rows),
        max_absolute_figure_delta_p=max(abs(row["delta_p"]) for row in figure_rows),
        best_outer=best["outer"], best_critical_p=best["calculated_p"],
        best_critical_F=best["calculated_F"],
        small_scale_cross_check=cross_check,
        finite_sum_checks=checks,
        max_v2_v3_delta=max(abs(r["v2_minus_v3"]) for r in figure_rows),
        paper_reproduced=False,
        comparisons=rows,
    )


CSV_FIELDS = (
    "method", "kind", "inner", "outer", "figure_y", "paper_p",
    "calculated_p", "delta_p", "paper_p_percent", "calculated_p_percent",
    "delta_p_percent", "paper_F", "calculated_F", "delta_F",
    "tolerance_p", "tolerance_p_percent", "tolerance_F", "passed",
    "table_p_passed", "table_F_passed", "v2_y", "v2_p", "v2_minus_v3", "source",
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


def plot(result, path):
    import matplotlib.pyplot as plt
    rows = result["comparisons"][5:]
    m = [r["outer"] for r in rows]
    fig, (ax, error) = plt.subplots(2, 1, figsize=(8.1, 5.4), sharex=True,
                                    gridspec_kw={"height_ratios": [2, 1]}, layout="constrained")
    ax.plot(m, [100*r["calculated_p"] for r in rows], label="Conditional entropy = 1", color="#14647c")
    ax.plot(m, [100*r["paper_p"] for r in rows], "--", label="Figure 2 (v3)", color="#d15a26")
    ax.scatter([51], [TABLE[-1][2]], s=50, label="Table V", zorder=4, color="#132639")
    ax.set_ylabel("Threshold per Pauli (%)")
    ax.legend(frameon=False, ncol=3, loc="lower center")
    ax.ticklabel_format(useOffset=False, axis="y")
    error.axhspan(-1e6*FIGURE_TOLERANCE, 1e6*FIGURE_TOLERANCE, color="#a2ddca", label="Half line width")
    error.plot(m, [1e6*r["delta_p"] for r in rows], color="#14647c")
    error.set_ylabel("Computed − Fig. 2 (×10⁻⁶)")
    error.set_xlabel("Outer code length m")
    error.legend(frameon=False, loc="upper right")
    for axis in (ax, error):
        axis.grid(color="#d9e0e4", alpha=.6)
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="metrics.json path; comparison.csv is written beside it")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    if args.plot:
        plot(result, args.output.with_name("comparison.png"))
    print(json.dumps({key: result[key] for key in (
        "table_passed", "figure_vertex_count", "figure_vertices_passed",
        "best_outer", "best_critical_p", "paper_reproduced")}, indent=2))


if __name__ == "__main__":
    main()
