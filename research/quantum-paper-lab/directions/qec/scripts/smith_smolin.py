"""Smith--Smolin Fig. 2 thresholds; exact, standard-library calculation."""

import argparse
import csv
from functools import lru_cache
import json
import math
from pathlib import Path

from cat_capacity import (
    cat_flags,
    conditional_information,
    hashing,
    single_rate,
    two_rate,
)


Y3 = (
    4930.273438, 4860.273438, 4891.875, 4952.1875, 5023.046875,
    5095.15625, 5163.476562, 5224.609375, 5278.984375, 5325.820312,
    5365.039062, 5397.929688, 5424.0625, 5445.15625, 5460.742188,
    5472.148438, 5479.726562, 5483.515625, 5484.375, 5482.265625,
    5478.046875, 5471.71875, 5463.710938, 5453.984375, 5442.617188,
    5430.390625, 5416.875, 5402.578125,
)
Y5 = (
    5102.304688, 5155.039062, 5195.507812, 5229.257812, 5259.179688,
    5286.171875, 5311.875, 5335.9375, 5359.101562, 5381.484375,
    5402.96875, 5423.632812, 5443.867188, 5462.851562, 5481.40625,
    5499.53125,
)
BASELINE_Y = {
    "hashing": 4289.726562,
    "single_5": 5105.703125,
    "5_in_5_baseline": 5257.929688,
}
FIGURE_TOLERANCE = 2e-6
TEXT_TOLERANCE = 5e-6
ROOT_BRACKET = (0.0, 0.24)
ROOT_ITERATIONS = 36


def paper_probability(y):
    """Convert the supplied Fig. 2 SVG y coordinate to depolarizing p."""
    return 0.1892 + (y - 4221.40625) * 0.0018 / (5593.59375 - 4221.40625)


def compositions(total, parts):
    """Yield nonnegative ordered compositions, with the last part implied."""
    if parts == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for rest in compositions(total - first, parts - 1):
            yield (first,) + rest


@lru_cache(maxsize=None)
def layout(inner, outer):
    """Multiplicities and exponents for all distinct joint distributions.

    Complementary nonzero inner weights differ by a known logical Pauli.
    Relabeling that frame preserves entropy, so weights w and n-w
    combine with total multiplicity C(n,w). Complementing
    every outer bit only permutes logical labels, hence the final factor 1/2.
    """
    classes = inner // 2 + 1
    entries = []
    for counts in compositions(outer, classes):
        ordered = math.factorial(outer)
        for count in counts:
            ordered //= math.factorial(count)
        class_weight = ordered * math.prod(
            math.comb(inner, w) ** count
            for w, count in enumerate(counts) if w
        )
        for zeros in range(counts[0] + 1):
            zero_weight = math.comb(counts[0], zeros)
            # For every nonzero class the two X branches after the basis
            # swap are identical. All outer strings on those positions agree.
            bit_weight = zero_weight * 2 ** (outer - counts[0])
            entries.append((class_weight * bit_weight / 2, counts, zeros))
    return tuple(entries)


def fast_flags(inner, outer, fidelity):
    """Entropy representatives in the frame of the lower inner weight."""
    if inner < 1 or inner % 2 == 0 or outer < 1:
        raise ValueError("positive odd inner and positive outer sizes required")
    base = cat_flags(inner, fidelity)
    channels = [(p[0], p[2], p[1], p[3]) for _, p in base]
    special = channels[0]
    for multiplicity, counts, zeros in layout(inner, outer):
        totals = [1.0, 1.0]
        contrasts = [1.0, 1.0]
        for logical_x in (0, 1):
            z = zeros if logical_x == 0 else counts[0] - zeros
            a, b = special[0], special[1]
            c, d = special[2], special[3]
            totals[logical_x] = (a + b) ** z * (c + d) ** (counts[0] - z)
            contrasts[logical_x] = (a - b) ** z * (c - d) ** (counts[0] - z)
            for w, count in enumerate(counts[1:], 1):
                channel = channels[w]
                a, b = channel[0], channel[1]
                totals[logical_x] *= (a + b) ** count
                contrasts[logical_x] *= (a - b) ** count
        values = (
            (totals[0] + contrasts[0]) / 2,
            (totals[0] - contrasts[0]) / 2,
            (totals[1] + contrasts[1]) / 2,
            (totals[1] - contrasts[1]) / 2,
        )
        yield multiplicity, values


def concatenated_rate(inner, outer, p):
    return conditional_information(fast_flags(inner, outer, 1 - p)) / (inner * outer)


def root_p(rate):
    """Bisect a sign change without using any paper value as an initializer."""
    lo, hi = ROOT_BRACKET
    flo, fhi = rate(lo), rate(hi)
    if not flo > 0 > fhi:
        raise ValueError(f"root not bracketed: {flo}, {fhi}")
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2
        if rate(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def comparison(method, paper, calculated, tolerance, source, **extra):
    delta = calculated - paper
    return dict(method=method, paper=paper, calculated=calculated, delta=delta,
                tolerance=tolerance, passed=abs(delta) <= tolerance,
                source=source, **extra)


def small_scale_cross_check():
    differences = []
    for inner, outer in ((3, 1), (3, 2), (3, 3), (5, 1), (5, 2)):
        fast = concatenated_rate(inner, outer, 0.19)
        direct = two_rate(inner, outer, 0.81)
        differences.append(abs(fast - direct))
    return dict(cases=5, fidelity=0.81,
                max_absolute_rate_difference=max(differences))


def calculate():
    roots = {}
    rows = []
    for inner, coordinates in ((3, Y3), (5, Y5)):
        for outer, y in enumerate(coordinates, 1):
            root = root_p(lambda p, n=inner, m=outer: concatenated_rate(n, m, p))
            roots[inner, outer] = root
            rows.append(comparison(
                f"{inner}_in_{outer}", paper_probability(y), root,
                FIGURE_TOLERANCE, "Fig. 2 SVG vertex", kind="figure_vertex",
                inner=inner, outer=outer, figure_y=y,
            ))

    baseline_rates = {
        "hashing": lambda p: hashing(1 - p),
        "single_5": lambda p: single_rate(5, 1 - p),
    }
    baseline_roots = {name: root_p(rate) for name, rate in baseline_rates.items()}
    baseline_roots["5_in_5_baseline"] = roots[5, 5]
    for name, y in BASELINE_Y.items():
        rows.append(comparison(
            name, paper_probability(y), baseline_roots[name], FIGURE_TOLERANCE,
            "Fig. 2 SVG baseline", kind="figure_baseline", figure_y=y,
        ))

    for inner, outer, paper in ((3, 19, 0.19086), (5, 16, 0.19088)):
        rows.append(comparison(
            f"text_{inner}_in_{outer}", paper, roots[inner, outer], TEXT_TOLERANCE,
            "page 3 prose", kind="text_approximation", inner=inner, outer=outer,
        ))

    families = {}
    for inner, coordinates in ((3, Y3), (5, Y5)):
        candidates = [(outer, roots[inner, outer]) for outer in range(1, len(coordinates) + 1)]
        outer, root = max(candidates, key=lambda item: item[1])
        families[f"{inner}_in_m"] = dict(
            scanned_outer=list(range(1, len(coordinates) + 1)),
            best_outer=outer, best_critical_p=root,
        )
    cross_check = small_scale_cross_check()
    # One outer bit gives the single inner code. Compare the two drawings
    # without using the solution of the physical model.
    drawing_gap = paper_probability(BASELINE_Y["single_5"]) - paper_probability(Y5[0])
    eps_gap = (1466 - 1458) * 0.0018 / (3555 - 301)
    return dict(
        paper="quant-ph/0604107v2",
        source_url="https://arxiv.org/pdf/quant-ph/0604107v2",
        scope="page 2 equations (5)-(6), page 3 Fig. 2 and two prose thresholds",
        model="P(I)=1-p; P(X)=P(Y)=P(Z)=p/3; inner Z repetition, outer X repetition; all syndromes retained",
        units="qubits per physical channel use; thresholds in depolarizing probability p",
        metric="[1-H(L|all syndromes)]/(n*m) = 0",
        training_steps=0, sampling_shots=0,
        root_bracket=list(ROOT_BRACKET), root_iterations=ROOT_ITERATIONS,
        figure_tolerance=FIGURE_TOLERANCE, text_tolerance=TEXT_TOLERANCE,
        figure_vertex_count=len(Y3) + len(Y5), figure_baseline_count=len(BASELINE_Y),
        figure_vertices_passed=sum(row["passed"] for row in rows
                                   if row["kind"] == "figure_vertex"),
        figure_baselines_passed=sum(row["passed"] for row in rows
                                    if row["kind"] == "figure_baseline"),
        text_checks_passed=sum(row["passed"] for row in rows
                               if row["kind"] == "text_approximation"),
        comparison_count=len(rows), comparisons_passed=sum(row["passed"] for row in rows),
        max_absolute_delta=max(abs(row["delta"]) for row in rows),
        families=families,
        single_five_check=dict(
            pdf_gap=drawing_gap, eps_gap=eps_gap,
            gap_between_pdf_tolerance_intervals=drawing_gap - 2 * FIGURE_TOLERANCE,
            calculated_difference=baseline_roots["single_5"] - roots[5, 1],
        ),
        small_scale_cross_check=cross_check,
        paper_reproduced=False,
        comparisons=rows,
    )


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                 allow_nan=False) + "\n")
    fields = ["method", "kind", "inner", "outer", "figure_y", "paper",
              "calculated", "delta", "tolerance", "passed", "source"]
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def plot(rows, output):
    """Overlay the 44 vertices and show the two readings of the same code."""
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FormatStrFormatter

    ink, blue, teal, red = "#192e43", "#175bac", "#007e72", "#b63a2c"
    with plt.rc_context({"font.size": 10, "text.color": ink, "axes.labelcolor": ink,
                         "xtick.color": ink, "ytick.color": ink, "axes.edgecolor": "#ced7dd"}):
        fig, (ax, detail) = plt.subplots(1, 2, figsize=(11.6, 4.7),
                                         gridspec_kw={"width_ratios": [1.7, 1]})
        fig.subplots_adjust(left=.083, right=.975, top=.76, bottom=.18, wspace=.38)
        fig.suptitle("Zero-rate thresholds for concatenated repetition codes",
                     x=.025, y=.96, ha="left", weight="bold", fontsize=16)
        for panel in (ax, detail):
            panel.spines[["top", "right"]].set_visible(False)
            panel.set_axisbelow(True)
        ax.set_title("Figure 2    /    Depolarizing channel", loc="left", pad=11)
        ax.grid(axis="y", color="#e5eaed")
        ax.set(xlabel="Outer code length  m", ylabel="Total Pauli error probability  p",
               xlim=(0, 29), ylim=(.1892, .19105),
               yticks=[.1892 + i * .0002 for i in range(10)], xticks=[1, 5, 10, 16, 19, 24, 28])
        ax.yaxis.set_major_formatter(FormatStrFormatter("%.4f"))
        for row, name in zip((r for r in rows if r["kind"] == "figure_baseline"),
                             ("Hashing", "Single 5", "5 in 5")):
            y = row["paper"]
            ax.axhline(y, color="#92a2ad", lw=1, ls="--")
            ax.text(28.4, y+.000028, name, color="#526777", ha="right", fontsize=9)
        for n, color in ((3, blue), (5, teal)):
            points = [r for r in rows if r.get("inner") == n and r["kind"] == "figure_vertex"]
            x = [r["outer"] for r in points]
            ax.plot(x, [r["calculated"] for r in points], color=color, label=f"{n} in m")
            ax.scatter(x, [r["paper"] for r in points], s=18, edgecolors=color, facecolors="white",
                       label="Paper" if n == 5 else None, zorder=3)
        ax.legend(loc="lower left", bbox_to_anchor=(0, .111), ncol=3, frameon=False)
        detail.set_title("Same five-qubit code", loc="left", pad=11)
        detail.grid(axis="x", color="#e5eaed")
        lookup = {r["method"]: r for r in rows}
        for y, key, label, color in [(1, "5_in_1", "5 in 1 vertex", teal),
                                     (0, "single_5", "Single 5 line", red)]:
            row = lookup[key]
            delta = row["delta"] * 1e6
            detail.errorbar(delta, y, xerr=1e6 * row["tolerance"], color=color,
                            marker="o", lw=2.5, capsize=6)
            detail.text(-6, y+.25, f"{label}    {delta:+.3f}", weight="bold", color=color)
        detail.axvline(0, lw=1.25, color=ink)
        detail.set(xlim=(-6.4, 3), ylim=(-.55, 1.68), yticks=[], xticks=[-6, -4, -2, 0, 2],
                   xlabel="Calculated p − paper p   (×10⁻⁶)")
        fig.text(.025, .027, "Smith & Smolin  ·  quant-ph/0604107v2, p. 3     |     Solid lines show calculations, circles show paper vertices and dashed lines show baselines. Bars show tolerance.",
                 color="#526777", fontsize=9)
        fig.savefig(output, dpi=160)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path,
                        help="metrics.json path; comparison.csv is written beside it")
    parser.add_argument("--plot", action="store_true", help="also write comparison.png (Matplotlib)")
    args = parser.parse_args()
    result = calculate()
    write_results(args.output, result)
    if args.plot:
        plot(result["comparisons"], args.output.with_name("comparison.png"))


if __name__ == "__main__":
    main()
