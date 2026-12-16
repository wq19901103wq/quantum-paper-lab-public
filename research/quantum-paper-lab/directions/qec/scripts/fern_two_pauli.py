"""Fern--Whaley Fig. 4 and Table VII two-Pauli thresholds, without sampling.

The five-bit inner syndrome distribution comes from fern_whaley.flags.  The
outer calculation uses the Fourier entropy integral and a controlled even
moment series; paper values are comparison targets, never root initializers.
"""

import argparse
import csv
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path

import fern_whaley as fw


ROOT_BRACKET = (0.10, 0.12)
ROOT_ITERATIONS = 52
ENTROPY_TOLERANCE = 2e-16
INTEGRATION_STEP = 0.005
INTEGRATION_CUTOFF = 40.0
FINE_STEP = 0.0025
FINE_CUTOFF = 56.0
SENSITIVITY_LIMIT = 2e-12
FIGURE_TOLERANCE = 2.5e-8
TABLE_TOLERANCE_PERCENT = 5e-9
TABLE_TOLERANCE = TABLE_TOLERANCE_PERCENT / 100
P_MIN = 0.113905
P_MAX = 0.113945
FIGURE_FIRST_Y = 918
FIGURE_Y_INCREMENTS = (
    338, 317, 297, 277, 259, 240, 223, 206, 189, 173,
    158, 143, 129, 115, 101, 88, 75, 64, 51, 41,
    29, 18, 9, -2, -11, -21, -29, -38, -47, -54,
    -62, -70, -77, -84, -91, -97, -104, -110, -115, -122,
    -126, -132, -138, -142, -146, -152, -155, -160, -164,
)
TABLE = (
    ("direct_hashing", 1, 1, 11.35460976),
    ("single_layer_5", 5, 1, 11.33392680),
    ("5_in_74", 5, 74, 11.39425214),
)
FIGURE_SOURCE = "Fig. 4 two.eps, arXiv:0708.1597v3 p.8"
TABLE_SOURCE = "Table VII two-Pauli column, arXiv:0708.1597v3 p.7"


def inner_classes(p):
    """Return (multiplicity,a,b,bias_a,bias_b) after exchanging X and Z.

    a,b are the joint masses of outer bit 0,1.  The biases multiply to give
    the logical outer-Z parity bias conditioned on inner/outer syndromes.
    """
    if not 0 < p < 1 / 3:
        raise ValueError("two-Pauli calculation requires 0 < p < 1/3")
    result = []
    for multiplicity, values in fw.flags(5, 2, p):
        a, b = values[0] + values[2], values[1] + values[3]
        if a <= 0 or b <= 0:
            raise ValueError("positive branch masses required in the root bracket")
        bias_a = (values[0] - values[2]) / a
        bias_b = (values[1] - values[3]) / b
        result.append((multiplicity, a, b, bias_a, bias_b))
    return result


@lru_cache(maxsize=4)
def integration_grid(step, cutoff):
    """Trapezoidal weights including 1/[(1+w^2)cosh(pi w/2)ln2]."""
    intervals = round(cutoff / step)
    if abs(intervals * step - cutoff) > 1e-12:
        raise ValueError("cutoff must be an integer multiple of step")
    weights = []
    for index in range(intervals + 1):
        w = index * step
        endpoint = 0.5 if index in (0, intervals) else 1.0
        weights.append(endpoint * step / (
            (1 + w * w) * math.cosh(math.pi * w / 2) * math.log(2)))
    return tuple(weights)


def x_conditional_entropy(outer, p, step=INTEGRATION_STEP,
                          cutoff=INTEGRATION_CUTOFF, details=False):
    """H(X|S) by Fourier integration over the log-likelihood ratio."""
    classes = inner_classes(p)
    components = []
    amplitude_bound = 0.0
    for multiplicity, a, b, _, _ in classes:
        amplitude = 2 * multiplicity * math.sqrt(a * b)
        components.append((amplitude, math.log(a / b) / 2))
        amplitude_bound += amplitude

    def values():
        for index, weight in enumerate(integration_grid(step, cutoff)):
            w = index * step
            f = math.fsum(amplitude * math.cos(phase * w)
                          for amplitude, phase in components)
            yield f ** outer * weight

    value = math.fsum(values())
    # |F|<=sum amplitudes<=1 and cosh(x)>=exp(x)/2 give this tail bound.
    tail_bound = (4 * amplitude_bound ** outer * math.exp(-math.pi * cutoff / 2)
                  / (math.pi * cutoff * cutoff * math.log(2)))
    if details:
        return dict(entropy=value, truncation_bound=tail_bound,
                    step=step, cutoff=cutoff, amplitude_bound=amplitude_bound)
    return value


def z_parity_information(outer, p, tolerance=ENTROPY_TOLERANCE, details=False):
    """I=1-H(Z|X,S), with unit-bias mass removed from the tail series."""
    classes = inner_classes(p)
    unit_mass = math.fsum(
        (multiplicity * a if abs(bias_a) == 1 else 0.0) +
        (multiplicity * b if abs(bias_b) == 1 else 0.0)
        for multiplicity, a, b, bias_a, bias_b in classes)
    terms = []
    for k in range(1, 1000001):
        exponent = 2 * k
        decaying = math.fsum(
            (0.0 if abs(bias_a) == 1
             else multiplicity * a * bias_a ** exponent) +
            (0.0 if abs(bias_b) == 1
             else multiplicity * b * bias_b ** exponent)
            for multiplicity, a, b, bias_a, bias_b in classes)
        # Future R_e is at most R_e(now), hence this is a rigorous bound on
        # every future nonconstant moment after removing unit_mass**outer.
        variable_moment = (unit_mass + decaying) ** outer - unit_mass ** outer
        terms.append(variable_moment /
                     (math.log(2) * exponent * (exponent - 1)))
        tail_bound = variable_moment / (2 * math.log(2) * (2 * k - 1))
        if k >= 2 and tail_bound <= tolerance:
            information = unit_mass ** outer + math.fsum(terms)
            if details:
                return dict(information=information, unit_mass=unit_mass,
                            series_terms=k, tail_bound=tail_bound)
            return information
    raise ArithmeticError("posterior-bias series did not converge")


def logical_residual(outer, p, details=False):
    """H(X,Z|S)-1=H(X|S)-I, evaluated without subtracting nearby entropies."""
    if not isinstance(outer, int) or outer < 1:
        raise ValueError("outer length must be a positive integer")
    hx_data = x_conditional_entropy(outer, p, details=True)
    iz_data = z_parity_information(outer, p, details=True)
    residual = hx_data["entropy"] - iz_data["information"]
    if details:
        return dict(residual=residual, entropy=1 + residual,
                    hx=hx_data["entropy"], hz=1 - iz_data["information"],
                    parity_information=iz_data["information"],
                    unit_mass=iz_data["unit_mass"],
                    series_terms=iz_data["series_terms"],
                    series_tail_bound=iz_data["tail_bound"],
                    integral_truncation_bound=hx_data["truncation_bound"])
    return residual


def logical_conditional_entropy(outer, p, details=False):
    if details:
        return logical_residual(outer, p, details=True)
    return 1 + logical_residual(outer, p)


@lru_cache(maxsize=None)
def threshold(outer):
    """The low-noise root on the fixed bracket, without paper initializers."""
    lo, hi = ROOT_BRACKET
    flo, fhi = logical_residual(outer, lo), logical_residual(outer, hi)
    if not flo < 0 < fhi:
        raise ValueError(f"root not bracketed for n2={outer}: {flo}, {fhi}")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if logical_residual(outer, mid) < 0:
            lo = mid
        else:
            hi = mid
    root = (lo + hi) / 2
    if abs(logical_residual(outer, root)) > SENSITIVITY_LIMIT:
        raise ArithmeticError(f"unconverged root for n2={outer}")
    return root


def figure_vertices():
    if len(FIGURE_Y_INCREMENTS) != 49:
        raise AssertionError("Fig. 4 must have 49 increments")
    y = FIGURE_FIRST_Y
    vertices = []
    for outer in range(51, 101):
        if outer > 51:
            y += FIGURE_Y_INCREMENTS[outer - 52]
        vertices.append((outer, y))
    return vertices


def paper_probability(y):
    return P_MIN + (y - 800) * (P_MAX - P_MIN) / 4000


def comparison_row(method, inner, outer, paper_p, calculated_p, tolerance, source,
                   kind, **extra):
    delta = calculated_p - paper_p
    passed = abs(delta) <= tolerance
    row = dict(method=method, kind=kind, n1=inner, n2=outer,
               paper_p=paper_p, calculated_p=calculated_p,
               paper_percent=100 * paper_p, calculated_percent=100 * calculated_p,
               delta_p=delta, delta_percentage_points=100 * delta,
               tolerance_p=tolerance, tolerance_percentage_points=100 * tolerance,
               passed=passed, conclusion="达标" if passed else "超差",
               source=source, **extra)
    return row


def shannon_entropy(probabilities):
    return -math.fsum(x * math.log2(x) for x in probabilities if x > 0)


def finite_entropy(outer, p):
    """Independent ordered-syndrome enumeration for small outer codes only."""
    grouped = fw.flags(5, 2, p)
    entropies, x_entropies, normalization = [], [], []
    for indices in itertools.product(range(5), repeat=outer):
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
                entropies.append(multiplicity * syndrome_mass * shannon_entropy(
                    [value / syndrome_mass for value in values]))
                x_entropies.append(multiplicity * syndrome_mass * shannon_entropy([
                    (values[0] + values[1]) / syndrome_mass,
                    (values[2] + values[3]) / syndrome_mass]))
    if abs(math.fsum(normalization) - 1) > 2e-12:
        raise ArithmeticError("finite syndrome sum is not normalized")
    entropy = math.fsum(entropies)
    hx = math.fsum(x_entropies)
    return dict(entropy=entropy, hx=hx, hz=entropy - hx)


def small_scale_cross_check():
    cases = []
    for outer in (1, 2, 3):
        for p in (0.11, 0.1139, 0.2):
            fast = logical_residual(outer, p, details=True)
            direct = finite_entropy(outer, p)
            cases.append(dict(n2=outer, p=p,
                              accelerated_entropy=fast["entropy"],
                              finite_entropy=direct["entropy"],
                              absolute_difference=abs(fast["entropy"] - direct["entropy"]),
                              accelerated_hx=fast["hx"], finite_hx=direct["hx"],
                              hx_absolute_difference=abs(fast["hx"] - direct["hx"]),
                              accelerated_hz=fast["hz"], finite_hz=direct["hz"],
                              hz_absolute_difference=abs(fast["hz"] - direct["hz"])))
    return dict(case_count=len(cases),
                max_absolute_difference=max(x["absolute_difference"] for x in cases),
                max_hx_absolute_difference=max(x["hx_absolute_difference"] for x in cases),
                max_hz_absolute_difference=max(x["hz_absolute_difference"] for x in cases),
                cases=cases)


def integration_sensitivity(roots):
    records = []
    for outer in (1, 50, 51, 74, 100):
        p = roots[outer]
        production = x_conditional_entropy(outer, p, details=True)
        fine = x_conditional_entropy(outer, p, FINE_STEP, FINE_CUTOFF, details=True)
        records.append(dict(n2=outer, p=p,
                            production_hx=production["entropy"], fine_hx=fine["entropy"],
                            absolute_entropy_difference=abs(fine["entropy"] - production["entropy"]),
                            production_step=INTEGRATION_STEP,
                            production_cutoff=INTEGRATION_CUTOFF,
                            fine_step=FINE_STEP, fine_cutoff=FINE_CUTOFF,
                            production_truncation_bound=production["truncation_bound"],
                            fine_truncation_bound=fine["truncation_bound"],
                            passed=abs(fine["entropy"] - production["entropy"]) <= SENSITIVITY_LIMIT))
    return records


def calculate():
    roots = {outer: threshold(outer) for outer in range(50, 101)}
    single_root = fw.finite_threshold(5, 2) / 100
    roots[1] = single_root
    comparisons = []
    direct_root = fw.finite_threshold(1, 2) / 100
    for method, inner, outer, paper_percent in TABLE:
        calculated = {1: direct_root, 5: single_root}[inner] if outer == 1 else roots[74]
        row = comparison_row(method, inner, outer, paper_percent / 100, calculated,
                             TABLE_TOLERANCE, TABLE_SOURCE, "table_VII")
        if method == "5_in_74":
            row.update(root_details=logical_residual(74, calculated, details=True))
        comparisons.append(row)

    for outer, y in figure_vertices():
        calculated = roots[outer]
        details = logical_residual(outer, calculated, details=True)
        comparisons.append(comparison_row(
            f"fig4_n2_{outer}", 5, outer, paper_probability(y), calculated,
            FIGURE_TOLERANCE, FIGURE_SOURCE, "figure_4", figure_y=y,
            figure_x=1620 + 104.8 * (outer - 50), root_details=details))

    figure_rows = [row for row in comparisons if row["kind"] == "figure_4"]
    table_rows = [row for row in comparisons if row["kind"] == "table_VII"]
    best = max(figure_rows, key=lambda row: row["calculated_p"])
    p50 = roots[50]
    y50 = 800 + (p50 - P_MIN) / ((P_MAX - P_MIN) / 4000)
    sensitivity = integration_sensitivity(roots)
    if not all(row["passed"] for row in sensitivity):
        raise ArithmeticError("Fourier step/cutoff sensitivity exceeds its budget")
    cross_check = small_scale_cross_check()
    if cross_check["max_absolute_difference"] > SENSITIVITY_LIMIT:
        raise ArithmeticError("independent finite enumeration disagrees")
    return dict(
        paper="Fern and Whaley, New lower bounds on the non-zero capacity of Pauli channels",
        paper_version="arXiv:0708.1597v3",
        source_url="https://arxiv.org/pdf/0708.1597v3#page=8",
        scope="Fig. 4 all 50 integer vertices n2=51..100 and Table VII two-Pauli first three rows",
        model="P(I)=1-2p,P(X)=P(Z)=p,P(Y)=0; five-bit inner code; n2 outer code; all syndromes retained",
        metric="physical p where syndrome-averaged H(X,Z|S)=1 bit",
        baseline="unencoded direct hashing; single-layer five-bit code listed separately",
        training_steps=0, sampling_shots=0, monte_carlo_rows=0,
        root_bracket=list(ROOT_BRACKET), root_iterations=ROOT_ITERATIONS,
        entropy_series_tolerance=ENTROPY_TOLERANCE,
        integration_step=INTEGRATION_STEP, integration_cutoff=INTEGRATION_CUTOFF,
        fine_integration_step=FINE_STEP, fine_integration_cutoff=FINE_CUTOFF,
        integration_sensitivity_limit=SENSITIVITY_LIMIT,
        integration_sensitivity=sensitivity,
        figure_tolerance_p=FIGURE_TOLERANCE,
        table_tolerance_percentage_points=TABLE_TOLERANCE_PERCENT,
        figure_vertex_count=len(figure_rows),
        figure_vertices_passed=sum(row["passed"] for row in figure_rows),
        table_count=len(table_rows), table_passed=sum(row["passed"] for row in table_rows),
        comparison_count=len(comparisons),
        comparisons_passed=sum(row["passed"] for row in comparisons),
        max_absolute_figure_delta_p=max(abs(row["delta_p"]) for row in figure_rows),
        best_n2=best["n2"], best_critical_p=best["calculated_p"],
        best_critical_percent=best["calculated_percent"],
        selection="maximum unrounded root over integer n2=51..100 only",
        n2_50=dict(calculated_p=p50, calculated_percent=100 * p50,
                   figure_x=1620.0, implied_figure_y=y50,
                   outside_figure=not 800 <= y50 <= 4800,
                   excluded_from_comparison_and_selection=True),
        red_clipping_endpoint=dict(x=1690, y=800, p=P_MIN,
                                   equivalent_n2=50 + (1690 - 1620) / 104.8,
                                   is_integer_vertex=False, excluded=True),
        small_scale_cross_check=cross_check,
        scope_reproduced=(all(row["passed"] for row in comparisons) and best["n2"] == 74),
        paper_reproduced=False,
        comparisons=comparisons,
    )


CSV_FIELDS = (
    "method", "kind", "n1", "n2", "figure_x", "figure_y", "paper_p",
    "calculated_p", "delta_p", "paper_percent", "calculated_percent",
    "delta_percentage_points", "tolerance_p", "tolerance_percentage_points",
    "passed", "conclusion", "source",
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


def plot(result, dest):
    """Show the original coordinates and the signed per-vertex residual."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    rows = [r for r in result["comparisons"] if r["kind"] == "figure_4"]
    n = [r["n2"] for r in rows]
    delta = [r["delta_p"] / FIGURE_TOLERANCE for r in rows]
    fig, (ax, diff) = plt.subplots(2, 1, sharex=True, figsize=(8.1, 5.7),
                                   height_ratios=(2.2, 1), layout="constrained")
    fig.suptitle("Two-Pauli channel  ·  5-bit inner code", weight="bold")
    for panel in (ax, diff):
        panel.spines[["top", "right"]].set_visible(False)
        panel.grid(axis="y", alpha=.2)
        panel.axvline(result["best_n2"], color="#9ea5ae", lw=1, ls=":")
    ax.plot(n, [r["calculated_p"] for r in rows], color="#135b86", lw=2,
            label="Calculated threshold")
    ax.plot(n, [r["paper_p"] for r in rows], ".--", color="#c35422", lw=1.1,
            ms=4, label="Fig. 4 vertices")
    table = next(r for r in result["comparisons"] if r["method"] == "5_in_74")
    ax.plot(table["n2"], table["paper_p"], "D", color="#183143", label="Table VII")
    ax.set_ylabel("Threshold p")
    ax.ticklabel_format(useOffset=False, style="plain", axis="y")
    ax.set_ylim(P_MIN, P_MAX)
    ax.legend(frameon=False, fontsize=9, loc="lower center")
    diff.axhspan(-1, 1, color="#79bda4", alpha=.4)
    diff.plot(n, delta, color="#135b86", lw=1.5)
    diff.scatter([k for k, v in zip(n, delta) if abs(v) <= 1],
                 [v for v in delta if abs(v) <= 1], s=25, color="#127857", zorder=4)
    diff.text(.98, .78, f"{result['figure_vertices_passed']}/{len(rows)} within half a line width",
              ha="right", transform=diff.transAxes, color="#127857")
    diff.set(xlim=(50, 101), ylim=(-7, 114), xticks=[51, 60, 70, 74, 80, 90, 100],
             xlabel="Outer phase-flip code length", ylabel="Difference /\nhalf line width")
    fig.savefig(dest, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="metrics.json path; comparison.csv is written beside it")
    parser.add_argument("--plot", action="store_true", help="also write comparison.png")
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    if args.plot:
        plot(result, args.output.with_name("comparison.png"))
    print(json.dumps({key: result[key] for key in (
        "table_passed", "figure_vertex_count", "figure_vertices_passed",
        "best_n2", "best_critical_p", "scope_reproduced", "paper_reproduced")},
        indent=2))


if __name__ == "__main__":
    main()
