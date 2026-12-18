#!/usr/bin/env python3
"""Finite-Fock maximum-entropy lower bounds for ideal dense-coding counts."""
import argparse
import csv
import json
import math
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction as Q
from pathlib import Path

import dense_bounds as certified


def finite_max_entropy(mean, cutoff):
    """Return entropy and checks for the exponential-family maximizer."""
    if not math.isfinite(mean) or mean < 0 or mean > cutoff:
        raise ValueError("mean must lie in [0, cutoff]")
    if mean == 0:
        probs = [1.0] + [0.0] * cutoff
    elif mean == cutoff:
        probs = [0.0] * cutoff + [1.0]
    else:
        levels = list(range(cutoff + 1))

        def stats(beta):
            anchor = 0 if beta >= 0 else cutoff
            weights = [math.exp(-beta * (k - anchor)) for k in levels]
            z = math.fsum(weights)
            p = [w / z for w in weights]
            return math.fsum(k * q for k, q in zip(levels, p)), p

        lo, hi = -1.0, 1.0
        while stats(lo)[0] < mean:
            lo *= 2
        while stats(hi)[0] > mean:
            hi *= 2
        for _ in range(180):
            mid = (lo + hi) / 2
            if mid in (lo, hi):
                break
            if stats(mid)[0] > mean:
                lo = mid
            else:
                hi = mid
        _, probs = stats((lo + hi) / 2)
    norm = math.fsum(probs)
    actual_mean = math.fsum(k * p for k, p in enumerate(probs))
    entropy = -math.fsum(p * math.log(p) for p in probs if p > 0)
    if abs(norm - 1) > 1e-12 or abs(actual_mean - mean) > 1e-12 or min(probs) < 0:
        raise ArithmeticError("invalid photon probabilities")
    ratio = probs[1]/probs[0] if cutoff and probs[0] else None
    return entropy, norm, actual_mean, min(probs), ratio


def dense(n):
    return math.log1p(n + n * n)


def thermal(n):
    return (1 + n) * math.log1p(n) - n * math.log(n) if n else 0.0


def bisect_root(fn, left, right):
    fl, fr = fn(left), fn(right)
    if fl * fr > 0:
        raise ValueError("root is not bracketed")
    for _ in range(100):
        mid = (left + right) / 2
        if mid in (left, right):
            break
        fm = fn(mid)
        if fm == 0:
            return mid, mid
        if fl * fm <= 0:
            right, fr = mid, fm
        else:
            left, fl = mid, fm
    return left, right


def finite_gap_bounds(q, cutoff):
    """Exact finite mean and outward bounds for D-H at rational q."""
    m = cutoff + 1
    tail = q**m
    z = (1-tail)/(1-q)
    n = q/(1-q) - m*tail/(1-tail)
    # H = log(Z) - n log(q). Reduce log arguments outwards before the series.
    def log_interval(x):
        unit = 10**54
        a = (x.numerator*unit)//x.denominator
        return (certified.log_bounds(Q(a, unit))[0],
                certified.log_bounds(Q(a+1, unit))[1])
    gap = certified.add(certified.sub(log_interval(1+n+n*n), log_interval(z)),
                        certified.mul(log_interval(q), n))
    return n, gap


def certify_finite(q, cutoff):
    # Decimal neighbors of the computed ratio. Sign tests, not float widths,
    # determine the finite-dimensional bracket.
    scale = 10**13
    k = math.floor(q*scale)
    low, high = Q(k-1, scale), Q(k+2, scale)
    a, ga = finite_gap_bounds(low, cutoff)
    b, gb = finite_gap_bounds(high, cutoff)
    if not (1 < a < b < 2 and ga[1] < 0 < gb[0]):
        raise ArithmeticError("unresolved finite crossing")
    return dict(q_lower=str(low), q_upper=str(high),
                root_lower=certified.text(a), root_upper=certified.text(b),
                lower_gap_max=certified.text(ga[1]), upper_gap_min=certified.text(gb[0]))


def calculate():
    gibbs = certified.bisect(certified.gap, Q(0), Q(1), Q(2))
    rows = []
    for cutoff in (8, 16, 32, 64, 128, 256):
        def gap(n):
            return dense(n) - finite_max_entropy(n, cutoff)[0]
        lo, hi = bisect_root(gap, 1.0, 2.0)
        nstar = (lo + hi) / 2
        entropy, norm, mean, minp, q = finite_max_entropy(nstar, cutoff)
        bracket = certify_finite(q, cutoff)
        rows.append(dict(cutoff=cutoff, estimate=nstar, bracket=bracket,
                         finite_entropy_nat=entropy, gibbs_upper_nat=thermal(nstar),
                         dense_nat=dense(nstar), normalization=norm, mean=mean,
                         min_probability=minp, finite_capacity_gap_nat=gap(nstar),
                         gibbs_capacity_gap_nat=dense(nstar)-thermal(nstar)))
    return rows, gibbs


def summarize(rows, gibbs):
    root = Decimal(certified.text(sum(gibbs)/2))
    fmt = lambda x, digits: x.quantize(Decimal(digits), rounding=ROUND_HALF_UP)
    r = (1+2*root).ln()/2
    displayed_r = fmt(r, ".0001")
    from_r = ((2*displayed_r).exp()-1)/2
    first = next(i for i in range(1, 201) if dense(i/20) > thermal(i/20))
    comparisons = []
    for source, printed, limit in (("BK Eq.14", "1.884", "0.0005"),
                                   ("Lee Eq.19", "1.8835", "0.00005"),
                                   ("Samanta Fig.2", "1.883", "0.0005")):
        n = Decimal(printed)
        gap = (1+n+n*n).ln() - (1+n)*(1+n).ln() + n*n.ln()
        delta = root-n
        # Unrounded endpoints must give a single verdict.
        left, right = gibbs
        tol = Q(limit)
        ok = Q(printed)-tol <= left <= right <= Q(printed)+tol
        if not ok and not (right < Q(printed)-tol or left > Q(printed)+tol):
            raise ArithmeticError("unresolved display precision")
        comparisons.append(dict(source=source, paper_n=printed, simulation_n=str(root),
                                difference=str(delta), tolerance=limit, passed=ok,
                                at_paper_gap_nat=str(gap), at_paper_gap_bit=str(gap/Decimal(2).ln())))
    return dict(model="mean-constrained photon counting", capacity_unit="nat/use",
                gibbs_root=certified.interval(gibbs), rows=rows,
                threshold_comparison=comparisons,
                display_only=dict(direct=str(fmt(root, ".001")),
                                  via_four_decimals=str(fmt(fmt(root, ".0001"), ".001")),
                                  displayed_r=str(displayed_r), n_from_displayed_r=str(from_r),
                                  first_grid_above=str(Decimal(first)/20)))


def run(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with localcontext() as ctx:
        ctx.prec = 42
        report = summarize(*calculate())
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    comparisons = report["threshold_comparison"]
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=comparisons[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
