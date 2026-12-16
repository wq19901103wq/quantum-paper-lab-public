#!/usr/bin/env python3
"""Exact high-fidelity thresholds for Shor & Smolin's non-complete-syndrome code.

Reference: P. W. Shor and J. A. Smolin, "Quantum Error-Correcting Codes Need
Not Completely Reveal the Error Syndrome", arXiv:quant-ph/9604006v2, pp. 4-5
(protocol and eqs. 6-7), p. 7 (thresholds), p. 11 (Tables I-II), p. 13 (Fig. 3).

The calculation is deterministic and uses only the Python standard library.
Each of the k input pairs is an independent Werner state with Bell-state
probabilities (f, (1-f)/3, (1-f)/3, (1-f)/3).  The first pair is the source
and pairs 2..k are targets.  The Table I bilateral XOR maps the two-bit Bell
label (x, z), where x is the amplitude bit and z the phase bit, by

    source: x_s' = x_s,              z_s' = z_s XOR z_t
    target: x_t' = x_t XOR x_s,      z_t' = z_t.

Only the target amplitude x_t' ("same" = 0, "different" = 1) is read out;
the target phase z_t is traced out.  For each readout branch, the four
conditional source Bell probabilities are normalized and their Shannon
entropy is computed.  S(k, f) is the branch-probability-weighted average of
those entropies, and the yield is D(k, f) = (1 - S(k, f)) / k.

The paper's eqs. (6)-(7) have subscript/normalization ambiguities.  This
implementation follows the Table I transfer directly rather than copying
those literal formulas.  No sampling, training, fitting, or postselection is
used. See shor_smolin_figure.py for the separate Fig. 3 comparison.
"""

import argparse
import csv
import json
import math
from pathlib import Path


TOLERANCE = 5e-5  # absolute tolerance in fidelity f
ROOT_BRACKET = (0.5, 1.0)  # isolates the high-fidelity S = 1 crossing
ROOT_ITERATIONS = 60

SOURCE_URL = "https://arxiv.org/pdf/quant-ph/9604006v2"
PAPER = ("Shor & Smolin, Quantum Error-Correcting Codes Need Not Completely "
         "Reveal the Error Syndrome")
PAPER_VERSION = "arXiv:quant-ph/9604006v2"
SOURCE_PAGES = "pp. 4-5 (protocol, eqs. 6-7), p. 7 (thresholds), p. 11 (Tables I-II), p. 13 (Fig. 3)"

# Table II, p. 11, k = 1..14.  The k = 1 row is the direct hashing baseline.
TABLE_II = (
    (1, 0.8107),
    (2, 0.8115),
    (3, 0.8099),
    (4, 0.8101),
    (5, 0.8096),
    (6, 0.8100),
    (7, 0.8098),
    (8, 0.8101),
    (9, 0.8101),
    (10, 0.8103),
    (11, 0.8104),
    (12, 0.8106),
    (13, 0.8107),
    (14, 0.8108),
)

# Bell labels in the order used by the source-pair probabilities below.
# x = 0: Phi (same computational bits), x = 1: Psi (different bits).
# z = 0: + phase, z = 1: - phase.
BELL_LABELS = ((0, 0), (0, 1), (1, 0), (1, 1))


def entropy(probabilities):
    """Shannon entropy in bits; zero-probability terms are omitted."""
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0.0)


def werner_probabilities(fidelity):
    """Return (P(Phi+), P(Phi-), P(Psi+), P(Psi-)) for a Werner input."""
    if not 0.0 <= fidelity <= 1.0:
        raise ValueError("fidelity must lie in [0, 1]")
    q = (1.0 - fidelity) / 3.0
    return (fidelity, q, q, q)


def bilateral_xor(source, target):
    """Apply the Table I bilateral XOR to two Bell labels.

    Each label is (x, z): x is the amplitude bit and z the phase bit.
    The returned pair is (new_source, new_target).  Reading out the target
    amplitude after this map is the "same/different" readout.
    """
    xs, zs = _label(source)
    xt, zt = _label(target)
    return (xs, zs ^ zt), (xt ^ xs, zt)


def _label(label):
    if (not isinstance(label, tuple) or len(label) != 2
            or any(bit not in (0, 1) or isinstance(bit, bool) for bit in label)):
        raise ValueError("a Bell label must be a pair of bits (x, z)")
    return label


def _validate_k(k):
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError("k must be a positive integer")
    return k


def branch_probability_and_source_distribution(k, fidelity, weight):
    """Return one readout-weight branch and its conditional source state.

    ``weight`` is the number of "different" readouts among the k-1 targets.
    All branches with that Hamming weight have the same conditional source
    distribution, so the returned probability includes the binomial
    multiplicity C(k-1, weight).

    The source probabilities are ordered as (x_s, z_s) =
    (0,0), (0,1), (1,0), (1,1).  If the branch has zero probability (possible
    at fidelity 1 for weight > 0), its probability is 0 and its conditional
    probabilities are all zero.
    """
    k = _validate_k(k)
    if k < 2:
        raise ValueError("a readout branch requires k >= 2")
    if not 0.0 <= fidelity <= 1.0:
        raise ValueError("fidelity must lie in [0, 1]")
    if not isinstance(weight, int) or isinstance(weight, bool) or not 0 <= weight <= k - 1:
        raise ValueError("weight must be an integer in [0, k-1]")

    q = (1.0 - fidelity) / 3.0
    f_plus_q = fidelity + q
    two_q = 2.0 * q

    # Sum of the source x=0 and x=1 marginal weights for one branch.
    base0 = (f_plus_q ** (k - weight)) * (two_q ** weight)
    base1 = (f_plus_q ** weight) * (two_q ** (k - weight))

    # For x_s = 0, the source phase is the XOR of k-weight (f,q) factors
    # and weight (q,q) factors.  A single (q,q) factor uniformizes the XOR.
    if weight == 0:
        p00 = ((f_plus_q ** k) + ((fidelity - q) ** k)) / 2.0
        p01 = ((f_plus_q ** k) - ((fidelity - q) ** k)) / 2.0
    else:
        p00 = base0 / 2.0
        p01 = base0 / 2.0

    # For x_s = 1 there is always at least one (q,q) factor (k-weight >= 1).
    p10 = base1 / 2.0
    p11 = base1 / 2.0
    masses = (p00, p01, p10, p11)
    branch_total = math.fsum(masses)
    multiplicity = math.comb(k - 1, weight)
    probability = multiplicity * branch_total
    if branch_total > 0.0:
        conditional = tuple(mass / branch_total for mass in masses)
    else:
        conditional = (0.0, 0.0, 0.0, 0.0)
    return probability, conditional


def conditional_entropy(k, fidelity):
    """Return S(k, f): H(source Bell label | all same/different readouts)."""
    k = _validate_k(k)
    if not 0.0 <= fidelity <= 1.0:
        raise ValueError("fidelity must lie in [0, 1]")
    if k == 1:
        return entropy(werner_probabilities(fidelity))

    terms = []
    for weight in range(k):
        probability, conditional = branch_probability_and_source_distribution(
            k, fidelity, weight
        )
        if probability > 0.0:
            terms.append(probability * entropy(conditional))
    return math.fsum(terms)


def yield_rate(k, fidelity):
    """Return the per-pair yield D(k, f) = (1 - S(k, f)) / k."""
    k = _validate_k(k)
    return (1.0 - conditional_entropy(k, fidelity)) / k


# A readable alias for callers that want the paper's yield(k, f) notation.
yield_k_f = yield_rate


def threshold(k):
    """Return the high-fidelity root S(k, f) = 1 by deterministic bisection."""
    k = _validate_k(k)
    lo, hi = ROOT_BRACKET
    s_lo = conditional_entropy(k, lo)
    s_hi = conditional_entropy(k, hi)
    if not (s_lo > 1.0 > s_hi):
        raise ValueError(
            f"S({k}, f) = 1 is not bracketed by {ROOT_BRACKET}: "
            f"S({lo})={s_lo}, S({hi})={s_hi}"
        )
    for _ in range(ROOT_ITERATIONS):
        mid = (lo + hi) / 2.0
        if conditional_entropy(k, mid) > 1.0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def condition(k):
    return f"k={k}"


def calculate():
    rows = []
    for k, paper in TABLE_II:
        calculated = threshold(k)
        delta = calculated - paper
        rows.append(dict(
            condition=condition(k),
            k=k,
            role="direct_hashing_baseline" if k == 1 else "table_ii",
            source="Table II, p. 11" if k > 1 else "Table II, p. 11; k=1 direct hashing baseline",
            paper=paper,
            calculated=calculated,
            delta=delta,
            tolerance=TOLERANCE,
            passed=abs(delta) <= TOLERANCE,
        ))

    passed = sum(row["passed"] for row in rows)
    failed = [row["condition"] for row in rows if not row["passed"]]
    best = min(rows, key=lambda row: row["calculated"])
    paper_best = min(rows, key=lambda row: row["paper"])
    baseline = rows[0]
    assert baseline["k"] == 1
    max_abs_delta = max(abs(row["delta"]) for row in rows)

    return dict(
        paper=PAPER,
        paper_version=PAPER_VERSION,
        source_url=SOURCE_URL,
        source_pages=SOURCE_PAGES,
        model=(
            "k independent Werner inputs with Bell probabilities "
            "(f, (1-f)/3, (1-f)/3, (1-f)/3); first pair source, remaining "
            "k-1 targets; Table I bilateral XOR (source phase z_s ^= z_t, "
            "target amplitude x_t ^= x_s) and target amplitude "
            "same/different readout; target phase traced; branch-weighted "
            "conditional Shannon entropy S(k,f) of the four source Bell "
            "probabilities; D(k,f) = (1-S(k,f))/k"
        ),
        metric=(
            "high-fidelity root f where S(k,f)=1 (equivalently D(k,f)=0), "
            "absolute tolerance 5e-5"
        ),
        baseline=(
            "k=1 direct hashing: S(1,f)=H(f,(1-f)/3,(1-f)/3,(1-f)/3) and "
            "D(1,f)=1-H"
        ),
        formula_note=(
            "Eqs. (6)-(7) have subscript/normalization ambiguities; the "
            "calculation follows the Table I bilateral-XOR transfer directly "
            "(source phase XOR target phase, target amplitude XOR source "
            "amplitude, target amplitude readout) and averages exact branch "
            "conditional entropies."
        ),
        units="fidelity f (dimensionless)",
        tolerance=TOLERANCE,
        sampling="none; exact closed-form branch probabilities and deterministic bisection",
        training_steps=0,
        root_bracket=list(ROOT_BRACKET),
        root_iterations=ROOT_ITERATIONS,
        table_ii_count=len(rows),
        table_ii_passed=passed,
        table_ii_failed=len(rows) - passed,
        table_ii_reproduced=(passed == len(rows)),
        paper_reproduced=False,
        failed_conditions=failed,
        max_absolute_delta=max_abs_delta,
        best_tested_k=best["k"],
        best_tested_threshold=best["calculated"],
        best_minus_baseline=best["calculated"] - baseline["calculated"],
        paper_minimum_k=paper_best["k"],
        paper_minimum_threshold=paper_best["paper"],
        best_minus_paper_minimum=best["calculated"] - paper_best["paper"],
        minimum_scope=(
            "minimum over the 14 tested Table II conditions (k=1..14) only; "
            "no claim of global optimality"
        ),
        figure3="See shor_smolin_figure.py and figure.csv for the separate Fig. 3 comparison.",
        upper_grid_counterexamples=[row["k"] for row in rows
                                    if math.ceil(row["calculated"]*10000)/10000 != row["paper"]],
        artifacts=dict(
            metrics="metrics.json",
            comparison="comparison.csv",
        ),
        comparisons=rows,
    )


def write_results(output, result):
    """Write metrics.json and the six-column comparison.csv beside it."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    fieldnames = ["condition", "paper", "calculated", "delta", "tolerance", "passed"]
    with (output.parent / "comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=fieldnames, lineterminator="\n",
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--output", required=True, type=Path,
        help="path of metrics.json; comparison.csv is written in the same directory",
    )
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == "__main__":
    main()
