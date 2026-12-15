"""Compare native QV polygons with a finite bootstrap and the empirical law."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

import numpy as np

import rlions_bands as prior

REF = prior.ROOT / "results/rlions-source-20261216/reference.json"
SEED = 20261216


def empirical(values, denominator):
    """Lattice law of the mean of n independent empirical draws, using FFT."""
    raw = np.asarray(values) * 4
    if not np.all(np.isfinite(raw) & (raw == np.rint(raw))):
        raise ValueError("expected quarter steps")
    counts = raw.astype(np.int64)
    n = len(values)
    first = counts.min()
    hist = np.bincount(counts - first) / n
    # The coefficient of index k in hist(z)^n gives P(sum - n*first = k).
    degree = (len(hist) - 1) * n
    length = 1 << degree.bit_length()
    prob = np.fft.irfft(np.fft.rfft(hist, n=length)**n, n=length)[:degree+1]
    if abs(prob.sum()-1) > 1e-10 or prob[prob < 0].sum() < -1e-10:
        raise ArithmeticError("unstable convolution")
    cdf = np.cumsum(prob.clip(min=0))
    result = []
    for p in (.025, .975):
        k = np.searchsorted(cdf, p)
        if cdf[k]-p < 1e-9 or (k and p-cdf[k-1] < 1e-9):
            raise ArithmeticError("quantile near a numerical boundary")
        result.append((int(k) + n*int(first)) / (4*n*denominator))
    return result


def finite(values, rng, verify=False):
    # lineplot sorts each group on the dependent variable before aggregating.
    a = np.sort(np.asarray(values))
    if verify:
        import seaborn
        if seaborn.__version__ != "0.13.2":
            raise ValueError("expected seaborn 0.13.2")
        other = np.random.default_rng()
        other.bit_generator.state = rng.bit_generator.state
        check = seaborn.algorithms.bootstrap(a, seed=other, n_boot=1000, func="mean")
    ids = rng.integers(0, len(a), (1000, len(a)), dtype=np.intp)
    draws = a[ids].mean(axis=1)
    if verify:
        np.testing.assert_array_equal(check, draws)
    return np.percentile(draws, [2.5, 97.5]).tolist()


def analyze(verify=False):
    meta, groups = prior.load_samples(prior.INPUT)
    source, old = [json.loads(f.read_text()) for f in (REF, prior.REFERENCE)]
    rng = np.random.default_rng(SEED)
    rows = []
    stats = {}
    for fig, methods in prior.METHODS.items():
        tol = .001 if fig == "4" else .01
        match = {"mean": 0, "bootstrap": 0, "convolution": 0}
        shifts = []
        for i, n in enumerate(prior.SIZES):
            cases = groups[n]
            den = mean(c["heuristic" if fig == "4" else "ops"] for c in cases)
            for method in methods:
                times = [c[method] for c in cases]
                scaled = [t / den for t in times]
                sampled = finite(scaled, rng, verify)
                law = empirical(times, den)
                paper = [meta[fig][method][i], *source[fig][method][i]]
                for v, prev in zip(paper[1:], old[fig][method][i], strict=True):
                    if prev is not None:
                        shifts.append(abs(v-prev))
                for label, key, value, target in (
                    ("mean", "mean", mean(scaled), paper[0]),
                    ("lower", "bootstrap", sampled[0], paper[1]),
                    ("upper", "bootstrap", sampled[1], paper[2]),
                    ("lower", "convolution", law[0], paper[1]),
                    ("upper", "convolution", law[1], paper[2])):
                    if not (math.isfinite(target) and math.isfinite(value)):
                        raise ValueError("non-finite reading")
                    diff = value - target
                    passed = abs(diff) <= tol
                    match[key] += int(passed)
                    rows.append(dict(figure=fig, method=method, ions=n, estimator=key,
                                     point=label, paper=target, local=value, delta=diff,
                                     tolerance=tol, passed=passed))
        size = len(methods)*len(prior.SIZES)
        if len(shifts) != size*2 - int(fig == "6") or max(shifts) > tol:
            raise ValueError("reference changed")
        stats[fig] = dict(centers=size, endpoints=2*size, passed=match,
                          common=len(shifts), max_reference_change=max(shifts))
    return dict(seed=SEED, resamples=1000, cases=1200, figures=stats,
                paper_reproduced=False,
                inputs={str(p.relative_to(prior.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (REF, prior.INPUT, prior.REFERENCE)}), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check-seaborn", action="store_true")
    args = parser.parse_args()
    stats, rows = analyze(args.check_seaborn)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(stats, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
