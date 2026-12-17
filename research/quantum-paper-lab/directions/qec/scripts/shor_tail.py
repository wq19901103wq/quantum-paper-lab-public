#!/usr/bin/env python3
"""Certify Shor & Smolin Table II's omitted zero-yield thresholds.

Only the statement about the continuous S(k,f)=1 roots for k >= 15 is in
scope.  The physical model and full same/different syndrome are identical to
shor_smolin.py.  Deterministic standard-library calculation; no sampling or
training.  Finite roots are proposed in binary64 but accepted only when
outward-rounded rational-endpoint intervals have strict signs.  Central
syndrome branches and separate parity recurrences cover the infinite tail.
"""

import argparse
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache
import json
import math
from pathlib import Path

import shor_smolin as legacy


PAPER_VERSION = "arXiv:quant-ph/9604006v2"
SOURCE_URL = "https://arxiv.org/pdf/quant-ph/9604006v2#page=11"
FOOTNOTE = ("The value of fidelity f for which S(k, f) = 1. Values of k not "
            "shown all work less well than the direct hashing method (k = 1).")
SCALE_DIGITS = 80
SCALE = 10 ** SCALE_DIGITS
DECIMAL_PRECISION = 110
LISTED_K = tuple(range(15, 31))
FINITE_TAIL_K = tuple(range(31, 49))
TAIL_START = {0: 50, 1: 49}  # first k of each parity handled by recurrence
INITIAL_ROOT_RADIUS = Fraction(1, 10 ** 9)
BASELINE_RADIUS = Fraction(1, 10 ** 14)
ROOT_RADIUS = Fraction(1, 10 ** 14)


def _validate(k, f):
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError("k must be a positive integer")
    if not isinstance(f, Fraction) or not 0 < f < 1:
        raise ValueError("f must be a rational number strictly between 0 and 1")


def _abc(f):
    q = (1 - f) / 3
    return f + q, 2 * q, f - q


def fixed(value, upper=False):
    """Outward-round a rational to an integer multiple of 1/SCALE."""
    scaled = value.numerator * SCALE
    if upper:
        return -((-scaled) // value.denominator)
    return scaled // value.denominator


def _mul_fraction(value, factor, upper=False):
    """Outward-round integer-scaled value times an exact rational."""
    scaled = value * factor.numerator
    if upper:
        return -((-scaled) // factor.denominator)
    return scaled // factor.denominator


def _mul_interval(factor, bounds):
    """Multiply a positive rational by a signed scaled interval."""
    if factor <= 0:
        raise ValueError("interval factor must be positive")
    return (_mul_fraction(bounds[0], factor),
            _mul_fraction(bounds[1], factor, True))


def _divide_positive(value, denominator, upper=False):
    """Divide nonnegative scaled numbers, returning a scaled result."""
    if value < 0 or denominator <= 0:
        raise ValueError("directed positive division received invalid input")
    numerator = value * SCALE
    if upper:
        return -((-numerator) // denominator)
    return numerator // denominator


@lru_cache(maxsize=4096)
def log_bounds(value):
    """Bracket each correctly rounded Decimal.ln by its two neighbors.

    Subtract the intervals as exact rationals. Round outward at both ends,
    with one extra fixed-point unit as a guard.
    """
    if not isinstance(value, Fraction) or value <= 0:
        raise ValueError("logarithm needs a positive rational")
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        x = Decimal(value.numerator).ln()
        y = Decimal(value.denominator).ln()
        lo = Fraction(x.next_minus()) - Fraction(y.next_plus())
        hi = Fraction(x.next_plus()) - Fraction(y.next_minus())
    return fixed(lo) - 1, fixed(hi, True) + 1


def binary_entropy_nats_bounds(a, b):
    """Bounds for (a+b)ln(a+b)-a ln(a)-b ln(b), a,b > 0."""
    if a <= 0 or b <= 0:
        raise ValueError("binary entropy masses must be positive")
    total = a + b
    log_total = log_bounds(total)
    log_a = log_bounds(a)
    log_b = log_bounds(b)
    total_interval = _mul_interval(total, log_total)
    a_interval = _mul_interval(a, log_a)
    b_interval = _mul_interval(b, log_b)
    lower = total_interval[0] - a_interval[1] - b_interval[1]
    upper = total_interval[1] - a_interval[0] - b_interval[0]
    return max(0, lower), upper


def _nats_to_bits(bounds):
    log_two = log_bounds(Fraction(2))
    return (_divide_positive(bounds[0], log_two[1]),
            _divide_positive(bounds[1], log_two[0], True))


def binary_entropy_bits_bounds(a, b):
    return _nats_to_bits(binary_entropy_nats_bounds(a, b))


def phase_deficit_bits_bounds(k, f):
    """Bounds for D=A^k(1-h2((1+(C/A)^k)/2))."""
    _validate(k, f)
    a, _, c = _abc(f)
    if c <= 0:
        raise ValueError("this high-fidelity calculation requires C > 0")
    r = (c / a) ** k
    one_plus = 1 + r
    one_minus = 1 - r
    plus = _mul_interval(one_plus, log_bounds(one_plus))
    minus = _mul_interval(one_minus, log_bounds(one_minus))
    # J=(1+r)ln(1+r)+(1-r)ln(1-r) >= 0; D=A^k J/(2 ln 2).
    j_lower = max(0, plus[0] + minus[0])
    j_upper = plus[1] + minus[1]
    log_two = log_bounds(Fraction(2))
    factor = a ** k / 2
    lower = _divide_positive(_mul_fraction(j_lower, factor), log_two[1])
    upper = _divide_positive(_mul_fraction(j_upper, factor, True),
                             log_two[0], True)
    return lower, upper


def conditional_entropy_bits_bounds(k, f):
    """Outward fixed-point bounds for S(k,f), in units of 1/SCALE bit.

    S=1+H(X|R)-D.  Every complementary readout-weight branch is summed
    separately; no tail or rounded-to-zero residual is used for finite k.
    """
    _validate(k, f)
    a, b, c = _abc(f)
    if c <= 0:
        raise ValueError("this high-fidelity calculation requires C > 0")
    h_nats_lower = 0
    h_nats_upper = 0
    for weight in range(k):
        multiplicity = math.comb(k - 1, weight)
        left = a ** (k - weight) * b ** weight
        right = a ** weight * b ** (k - weight)
        bounds = binary_entropy_nats_bounds(left, right)
        h_nats_lower += multiplicity * bounds[0]
        h_nats_upper += multiplicity * bounds[1]
    h_lower, h_upper = _nats_to_bits((h_nats_lower, h_nats_upper))
    d_lower, d_upper = phase_deficit_bits_bounds(k, f)
    return SCALE + h_lower - d_upper, SCALE + h_upper - d_lower


def _h2(p):
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -math.fsum((p * math.log2(p), (1 - p) * math.log2(1 - p)))


def entropy_proposal(k, f):
    """Stable binary64 evaluation, independent of the legacy implementation."""
    if k == 1:
        q = (1.0 - f) / 3.0
        return -math.fsum(p * math.log2(p) for p in (f, q, q, q) if p > 0)
    a, b, c = (float(x) for x in _abc(Fraction(f)))
    terms = []
    for weight in range(k):
        multiplicity = math.comb(k - 1, weight)
        left = a ** (k - weight) * b ** weight
        right = a ** weight * b ** (k - weight)
        terms.append(multiplicity * (left + right) * _h2(left / (left + right)))
    r = (c / a) ** k
    # log1p avoids cancelling the small phase deficit for large k.
    j = math.log1p(r) + r * math.log1p(r) + (1 - r) * math.log1p(-r)
    deficit = a ** k * j / (2 * math.log(2.0))
    return 1.0 + math.fsum(terms) - deficit


def root_proposal(k):
    """Binary64 bisection supplies only a candidate, never a certificate."""
    low, high = 0.5, 1.0
    for _ in range(70):
        middle = (low + high) / 2.0
        if entropy_proposal(k, middle) > 1.0:
            low = middle
        else:
            high = middle
    return (low + high) / 2.0


def _scaled_float(value):
    return value / SCALE


def _fraction_text(value):
    # Endpoints from base-10 grids and bisection have terminating decimals.
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        v = Decimal(value.numerator) / Decimal(value.denominator)
        if Fraction(v) != value:
            raise ArithmeticError("cannot write exact endpoint")
        return format(v, "f")


def _sign_interval(k, f):
    lower, upper = conditional_entropy_bits_bounds(k, f)
    return lower - SCALE, upper - SCALE


def _strict_crossing(k, center, radius):
    low = center - radius
    high = center + radius
    at_low = _sign_interval(k, low)
    at_high = _sign_interval(k, high)
    if not (at_low[0] > 0 and at_high[1] < 0):
        raise ArithmeticError(
            f"strict root bracket failed for k={k}: "
            f"low={tuple(_scaled_float(x) for x in at_low)}, "
            f"high={tuple(_scaled_float(x) for x in at_high)}"
        )
    return dict(
        lower=_fraction_text(low), upper=_fraction_text(high),
        width=float(2 * radius),
        s_minus_1_at_lower=[_scaled_float(x) for x in at_low],
        s_minus_1_at_upper=[_scaled_float(x) for x in at_high],
        s_minus_1_at_lower_scaled=[str(x) for x in at_low],
        s_minus_1_at_upper_scaled=[str(x) for x in at_high],
    )


def certified_root(k, proposal, final_radius):
    """Refine a proposed crossing with strict interval-sign bisection."""
    center = Fraction(round(proposal * 10**10), 10**10)
    low = center - INITIAL_ROOT_RADIUS
    high = center + INITIAL_ROOT_RADIUS
    _strict_crossing(k, center, INITIAL_ROOT_RADIUS)
    while high - low > 2 * final_radius:
        middle = (low + high) / 2
        sign = _sign_interval(k, middle)
        if sign[0] > 0:
            low = middle
        elif sign[1] < 0:
            high = middle
        else:
            raise ArithmeticError(f"interval cannot resolve root k={k}")
    center = (low + high) / 2
    bracket = _strict_crossing(k, center, (high - low) / 2)
    return center, low, high, bracket


def central_lower_bound(k, f):
    """Scaled lower bound L_k for H(X|R), from central complement branches."""
    _validate(k, f)
    a, b, _ = _abc(f)
    m = k // 2
    # Odd k: readout weights m and m+1 have DIFFERENT multiplicities.
    # Even k: the single central branch contributes twice its left mass.
    mass = math.comb(k, m) * (a * b) ** m
    lower = fixed(mass)
    if k % 2:
        entropy = binary_entropy_bits_bounds(a, b)
        lower = _mul_fraction(lower, Fraction(entropy[0], SCALE))
    return lower


def phase_upper_bound(k, f):
    """Scaled upper bound for D from the complete positive entropy series.

    With r=(C/A)^k, J=(1+r)ln(1+r)+(1-r)ln(1-r) has coefficients
    1/(n(2n-1)) <= 1 for n>=1.  Thus J <= r^2/(1-r^2), giving
    U_k=C^(2k) A^k / (2 ln(2) (A^(2k)-C^(2k))).
    """
    _validate(k, f)
    a, _, c = _abc(f)
    if c <= 0:
        raise ValueError("the high-fidelity phase bound requires C > 0")
    mass = c ** (2 * k) * a ** k / (2 * (a ** (2 * k) - c ** (2 * k)))
    log_two = log_bounds(Fraction(2))
    return _divide_positive(fixed(mass, True), log_two[0], True)


def central_certificate(k, f):
    lower = central_lower_bound(k, f)
    upper = phase_upper_bound(k, f)
    return dict(
        k=k,
        central_minus_phase_scaled=str(lower - upper),
        central_lower=_scaled_float(lower),
        phase_upper=_scaled_float(upper),
        strictly_positive=lower > upper,
    )


def lower_ratio(k, f):
    """Exact L_(k+2)/L_k for the same parity."""
    a, b, _ = _abc(f)
    if k % 2:
        factor = Fraction(4 * (k + 2), k + 3)
    else:
        factor = Fraction(4 * (k + 1), k + 2)
    return a * b * factor


def upper_ratio(k, f):
    """Exact U_(k+2)/U_k; it is always below the constant C^4/A^2."""
    a, _, c = _abc(f)
    t = c / a
    return c ** 4 / a ** 2 * (1 - t ** (2*k)) / (1 - t ** (2*k+4))


def upper_ratio_limit(f):
    a, _, c = _abc(f)
    return c ** 4 / a ** 2


def parity_certificate(residue, start, f):
    if start % 2 != residue:
        raise ValueError("wrong residue for tail start")
    first = central_certificate(start, f)
    low_ratio = lower_ratio(start, f)
    high_ratio = upper_ratio(start, f)
    ratio_limit = upper_ratio_limit(f)
    # L_(k+2)/L_k is nondecreasing for k>=2.  For U, writing x=r^(2k)
    # and y=r^4 gives ratio=C^4/A^2*(1-x)/(1-xy) <= C^4/A^2.
    # One exact comparison to that uniform limit covers the whole parity.
    if not first["strictly_positive"]:
        raise ArithmeticError(f"central tail does not start at k={start}")
    if not high_ratio <= ratio_limit or low_ratio < ratio_limit:
        raise ArithmeticError(f"parity ratio does not preserve k={start}")
    return dict(
        parity="even" if residue == 0 else "odd",
        first_k=start,
        first=first,
        lower_step_ratio=str(low_ratio),
        upper_step_ratio=str(high_ratio),
        upper_step_ratio_uniform_limit=str(ratio_limit),
        lower_step_ratio_approx=float(low_ratio),
        upper_step_ratio_approx=float(high_ratio),
        upper_step_ratio_uniform_limit_approx=float(ratio_limit),
        lower_step_ratio_nondecreasing=True,
        upper_step_ratio_below_limit=True,
        all_later_k=True,
    )


def calculate():
    # Independent proposals; legacy roots are consulted only after certification.
    baseline_center, baseline_low, baseline_high, baseline = certified_root(
        1, root_proposal(1), BASELINE_RADIUS
    )
    baseline_root = baseline_center
    previous = legacy.calculate()
    old_base = legacy.threshold(1)
    # Tail signs are evaluated at the rigorous upper endpoint of f_1.  Positive
    # S-1 there and S(k,1)=0 force a continuous root strictly above f_1.
    tail_f = baseline_high
    rows = []
    for k in LISTED_K:
        proposal = root_proposal(k)
        center, low, high, bracket = certified_root(k, proposal, ROOT_RADIUS)
        strict_delta_low = low - baseline_high
        strict_delta_high = high - baseline_low
        if strict_delta_low <= 0:
            raise ArithmeticError(f"k={k} does not strictly exceed baseline")
        baseline_sign = _sign_interval(k, tail_f)
        if baseline_sign[0] <= 0:
            raise ArithmeticError(f"k={k} is not positive at baseline upper endpoint")
        old_root = legacy.threshold(k)
        root = float(center)
        rows.append(dict(
            condition=f"k={k}", k=k, root=root,
            root_lower=_fraction_text(low), root_upper=_fraction_text(high),
            root_bracket_width=float(high - low),
            delta=float(center - baseline_root),
            delta_lower=_fraction_text(strict_delta_low), delta_upper=_fraction_text(strict_delta_high),
            strictly_above_baseline=True,
            s_minus_1_at_baseline_upper=[_scaled_float(x) for x in baseline_sign],
            root_sign_certificate=bracket,
            legacy_root=old_root,
            legacy_delta=old_root - old_base,
            legacy_minus_root=old_root - root,
            legacy_minus_proposal=old_root - proposal,
        ))

    finite_tail = []
    for k in FINITE_TAIL_K:
        sign = _sign_interval(k, tail_f)
        central = central_certificate(k, f=tail_f)
        passed = sign[0] > 0
        if not passed:
            raise ArithmeticError(f"finite tail sign failed at k={k}")
        finite_tail.append(dict(
            k=k, s_minus_1_interval=[_scaled_float(x) for x in sign],
            s_minus_1_interval_scaled=[str(x) for x in sign],
            strictly_positive=True,
            central_bound_sufficient=central["strictly_positive"],
            central_certificate=central,
        ))

    tail = [parity_certificate(residue, start, tail_f)
            for residue, start in sorted(TAIL_START.items())]
    max_crosscheck = max(abs(row["legacy_minus_root"]) for row in rows)
    max_proposal_crosscheck = max(abs(row["legacy_minus_proposal"]) for row in rows)
    return dict(
        paper="Shor & Smolin, Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome",
        paper_version=PAPER_VERSION,
        source_url=SOURCE_URL,
        table_ii_footnote=FOOTNOTE,
        scope=("Only omitted integer k>=15 high-fidelity continuous S(k,f)=1 roots "
               "versus the unrounded k=1 direct-hashing root; no full yield-curve "
               "or global-optimum claim and no Fig. 3 recalculation"),
        model=previous["model"],
        sampling="none; deterministic finite sums and exact parity recurrences",
        training_steps=0,
        numerical_method=dict(
            scale_digits=SCALE_DIGITS,
            decimal_precision=DECIMAL_PRECISION,
            directed_fixed_point=True,
            finite_summation="every readout weight, math.comb multiplicity, no truncation",
            rounding_rule=("Decimal.ln with 30 guard digits plus one full 1e-80 "
                           "outward unit on every logarithm; subsequent exact "
                           "integer/rational directed rounding"),
            zero_rounding_is_not_a_pass=True,
        ),
        baseline=dict(
            k=1, root=float(baseline_root), bracket=baseline,
            legacy_root=old_base,
            legacy_minus_root=old_base - float(baseline_root),
        ),
        listed_range=[15, 30],
        comparisons=rows,
        finite_tail_range=[31, 48],
        finite_tail_checks=finite_tail,
        tail_evaluation_f=_fraction_text(tail_f),
        tail_certificates=tail,
        tail_covers="odd k>=49 and even k>=50; k=31..48 certified separately",
        counterexamples=[],
        unresolved=[],
        all_omitted_k_strictly_above_baseline=True,
        table_note_threshold_claim_verified=True,
        maximum_legacy_root_difference=max_crosscheck,
        maximum_legacy_proposal_root_difference=max_proposal_crosscheck,
        previous_table_ii=dict(
            passed=previous["table_ii_passed"], failed=previous["table_ii_failed"],
            failed_k=[int(name.split("=")[1]) for name in previous["failed_conditions"]],
            note="Unchanged; this tail certificate does not repair Table II rounding discrepancies",
        ),
        paper_reproduced=False,
        reproduction_note=("Only the Table II footnote threshold statement is certified; "
                           "the previous five Table II discrepancies and separate Fig. 3 "
                           "comparison remain unchanged"),
        artifacts=dict(metrics="metrics.json", comparison="comparison.csv"),
    )


def write_results(output, result):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False,
                                 allow_nan=False) + "\n")
    fields = [
        "condition", "k", "root", "root_lower", "root_upper",
        "root_bracket_width", "delta", "delta_lower", "delta_upper",
        "strictly_above_baseline", "legacy_root", "legacy_delta",
        "legacy_minus_root", "legacy_minus_proposal",
    ]
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result["comparisons"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, type=Path,
                        help="metrics.json path; comparison.csv is written beside it")
    args = parser.parse_args()
    write_results(args.output, calculate())


if __name__ == "__main__":
    main()
