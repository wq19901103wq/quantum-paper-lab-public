"""Standard-library finite-bootstrap rank diagnostics; no seed search."""

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import rlions_bands as prior

ROOT = prior.ROOT
SOURCE = ROOT / "results/rlions-source-20261216"
TARGETS = (
    ("4", "x", 6, "lower"),
    ("4", "x", 6, "upper"),
    ("4", "heuristic", 6, "lower"),
    ("4", "heuristic", 18, "lower"),
    ("5", "q3", 6, "upper"),
)


def convolution(values):
    """Exact integer coefficients via carry-free Kronecker substitution."""
    counts = Counter(values)
    n = len(values)
    origin = min(counts)
    step = math.gcd(*(v - origin for v in counts))
    if not step:
        step = 1
    # Every coefficient <= n**n; a power-of-two base strictly above it.
    bits = (n**n).bit_length()
    degree = n * (max(counts) - origin) // step
    # Decode bytes once, avoiding repeated large-integer shifts.
    width = (bits + 7) // 8
    bits = width * 8
    packed = sum(c << (bits * ((v - origin) // step)) for v, c in counts.items())
    power = packed**n
    data = power.to_bytes((degree + 1) * width, "little")
    coeff = [
        int.from_bytes(data[i * width : (i + 1) * width], "little")
        for i in range(degree + 1)
    ]
    total = n**n
    if sum(coeff) != total:
        raise ArithmeticError("coefficient mass differs")
    return n * origin, step, coeff, total


def binomial_tail(n, p, k):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return math.fsum(
        math.exp(
            math.lgamma(n + 1)
            - math.lgamma(j + 1)
            - math.lgamma(n - j + 1)
            + j * math.log(p)
            + (n - j) * math.log1p(-p)
        )
        for j in range(k, n + 1)
    )


def log_power_difference(hi, lo, exponent):
    if hi <= lo or hi <= 0:
        return -math.inf
    if lo <= 0:
        return exponent * math.log(hi)
    return exponent * math.log(hi) + math.log(-math.expm1(exponent * math.log(lo / hi)))


def rank_cdf(cdf, threshold, k, weight, draws=1000):
    """CDF of (1-w)Y_(k)+wY_(k+1), ranks are one-based.

    Start with Y_(k+1)<=t. Crossing pairs a<=t<b require exactly k
    draws <=a, at least one equal a, and the next draw <=bmax.
    Multinomial sums telescope over b; ties are already in the first term.
    """

    def f(i):
        return 0.0 if i < 0 else cdf[min(i, len(cdf) - 1)]

    edge = math.floor(threshold)
    if edge < 0:
        return 0.0
    if edge >= len(cdf) - 1:
        return 1.0
    base = binomial_tail(draws, f(edge), k + 1)
    logchoose = math.lgamma(draws + 1) - math.lgamma(k + 1) - math.lgamma(draws - k + 1)
    terms = []
    for a in range(edge + 1):
        bmax = min(len(cdf) - 1, math.floor((threshold - (1 - weight) * a) / weight))
        if bmax <= edge:
            continue
        left = log_power_difference(f(a), f(a - 1), k)
        right = log_power_difference(1 - f(edge), 1 - f(bmax), draws - k)
        terms.append(math.exp(logchoose + left + right))
    return min(1.0, max(0.0, base + math.fsum(terms)))


def distribution(values, denominator):
    raw = [int(v * 4) for v in values]
    if any(v * 4 != r for v, r in zip(values, raw)):
        raise ValueError("not quarter-step durations")
    origin, step, coeff, total = convolution(raw)
    cumulative = []
    s = 0
    for c in coeff:
        s += c
        cumulative.append(s / total)
    scale = 4 * len(values) * denominator
    return origin, step, cumulative, scale, coeff, total


def analyze():
    _, groups = prior.load_samples(prior.INPUT)
    reference = json.loads((SOURCE / "reference.json").read_text())
    with (SOURCE / "comparison.csv").open() as f:
        old = list(csv.DictReader(f))
    rows, details, cache = [], {}, {}
    for fig, method, ions, endpoint in TARGETS:
        key = (fig, method, ions)
        if key not in cache:
            cases = groups[ions]
            den = mean(c["heuristic" if fig == "4" else "ops"] for c in cases)
            cache[key] = distribution([c[method] for c in cases], den)
        origin, step, cdf, scale, coeff, total = cache[key]
        p = 0.025 if endpoint == "lower" else 0.975
        h = 999 * p
        k, w = math.floor(h) + 1, h - math.floor(h)
        target = reference[fig][method][prior.SIZES.index(ions)][endpoint == "upper"]
        tol = 0.001 if fig == "4" else 0.01

        def probability_cdf(t):
            return rank_cdf(cdf, (t * scale - origin) / step, k, w)

        # Readings are not lattice-boundary values. nextafter implements closed band.
        below = probability_cdf(math.nextafter(target - tol, -math.inf))
        above = probability_cdf(target + tol)
        qindex = next(i for i, v in enumerate(cdf) if v >= p)
        local = (origin + step * qindex) / scale
        previous = next(
            float(r["local"])
            for r in old
            if r["figure"] == fig
            and r["method"] == method
            and int(r["ions"]) == ions
            and r["point"] == endpoint
            and r["estimator"] == "bootstrap"
        )
        row = dict(
            figure=fig,
            method=method,
            ions=ions,
            endpoint=endpoint,
            paper=target,
            fixed_seed=previous,
            fixed_seed_delta=previous - target,
            infinite_quantile=local,
            infinite_delta=local - target,
            tolerance=tol,
            probability_in_band=above - below,
            probability_below=below,
            probability_above=1 - above,
        )
        rows.append(row)
        # Keep a compact local exact law around the paper reading and tolerance.
        lo = max(0, math.floor(((target - 2 * tol) * scale - origin) / step))
        hi = min(len(cdf) - 1, math.ceil(((target + 2 * tol) * scale - origin) / step))
        details[":".join(map(str, (fig, method, ions, endpoint)))] = dict(
            ranks=[k, k + 1],
            interpolation_weight=w,
            origin=origin,
            step=step,
            normalized_scale=scale,
            coefficient_total=str(total),
            local_law=[
                dict(
                    index=i,
                    value=(origin + step * i) / scale,
                    coefficient=str(coeff[i]),
                    cdf=cdf[i],
                )
                for i in sorted(
                    {
                        j
                        for center in (
                            lo,
                            hi,
                            qindex,
                            round((target * scale - origin) / step),
                        )
                        for j in range(max(0, center - 1), min(len(cdf), center + 2))
                    }
                )
            ],
            local_law_selection="three lattice sites around quantile, reading, and reading +/- 2 tolerances",
            cdf_at_band=[below, above],
        )
    inputs = [prior.INPUT, SOURCE / "reference.json", SOURCE / "comparison.csv"]
    return dict(
        identity="local_finite_bootstrap_diagnostic",
        paper_reproduced=False,
        cases_per_group=100,
        resamples=1000,
        rows=rows,
        distributions=details,
        probability_numerics="exact integer convolution; binary64 log-binomial/multinomial sums",
        inputs={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in inputs
        },
    ), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
