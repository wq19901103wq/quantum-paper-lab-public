#!/usr/bin/env python3
"""Finite local scatter for 0903.0851v1 §III, Eqs. (17),(18),(21).

Run: python3 -B /path/to/scripts/w_scatter_biseparable.py
Stdlib only; JSON stdout; no files written. This is not the authors' sampling
distribution (distribution, seed and sample count were not published).
"""
import csv
import importlib.util
import itertools
import json
import math
from pathlib import Path
import random

SEED = 20261214
Q_TOL = 1e-10
DELTA_TOL = 0.02
SIGNS = ((1, 1, 1, 1), (1, -1, -1, 1),
         (1, 1, -1, -1), (1, -1, 1, -1))
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("scatter_existing_boundary", HERE / "w_state_verification.py")
boundary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boundary)
FIGURES = ((4, .1, "2+2"), (5, .1, "1+3"), (6, .4, "1+3"),
           (7, .7, "1+3"), (8, .9, "1+3"))


def direction(rng, n):
    """Complex Haar direction inside one block's single-excitation sector."""
    a = [complex(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
    norm = math.sqrt(sum(abs(z)**2 for z in a))
    return [z / norm for z in a]


def tensor(a, b, modes):
    """Full 16-dimensional product, blocks ordered as vacuum then singles.

    Each block has at most one excitation; the tensor has up to two.
    Bit i denotes excitation in mode i. No cross-block coherence is dropped.
    """
    other = [i for i in range(4) if i not in modes]
    state = [0j] * 16
    for i, ai in enumerate(a):
        for j, bj in enumerate(b):
            mask = (0 if i == 0 else 1 << modes[i-1])
            mask |= (0 if j == 0 else 1 << other[j-1])
            state[mask] = ai * bj
    return state


def observe(state):
    p = abs(state[0])**2
    single = [state[1 << i] for i in range(4)]
    q = sum(abs(z)**2 for z in single)
    r = sum(abs(z)**2 for i, z in enumerate(state) if i.bit_count() >= 2)
    # Unconditional W projection probabilities, summing to q.
    projections = [abs(sum(s*z for s, z in zip(row, single))/2)**2 for row in SIGNS]
    return dict(p=p, q=q, r=r, projections=projections)


def delta(projections, q):
    return 1 - sum((v/q)**2 for v in projections)


def pure(rng, q, cut):
    # x,y are excitation probabilities of the two blocks. q=x+y-2xy.
    # Uniform x on [0,1], conditioned on feasible y; both branches retained.
    while True:
        x = rng.random()
        if abs(1-2*x) < 1e-14:
            continue
        y = (q-x)/(1-2*x)
        if 0 <= y <= 1:
            break
    n = 2 if cut == "2+2" else 1
    choices = list(itertools.combinations(range(4), n))
    modes = rng.choice(choices)
    a = [math.sqrt(1-x)] + [math.sqrt(x)*z for z in direction(rng, n)]
    b = [math.sqrt(1-y)] + [math.sqrt(y)*z for z in direction(rng, 4-n)]
    return observe(tensor(a, b, modes))


def mix(left, right, weight):
    """Mix density operators via unconditional probabilities, then condition."""
    result = {k: weight*left[k] + (1-weight)*right[k] for k in ("p", "q", "r")}
    result["projections"] = [weight*a + (1-weight)*b
                             for a, b in zip(left["projections"], right["projections"])]
    return result


def mixed(rng, q, cut):
    # Components have different q_i and independently chosen partitions/phases.
    # Draw q_lo uniform (0,q), q_hi uniform (q,1); solve the classical weight.
    lo, hi = q*rng.random(), q+(1-q)*rng.random()
    weight = (hi-q)/(hi-lo)
    return mix(pure(rng, lo, cut), pure(rng, hi, cut), weight)


def applicable_interval(q):
    # Same low-r branch as existing curves; do not extrapolate across the gap.
    return (0., ((1-q)-math.sqrt(1-2*q))/2 if q <= .5 else 1-q-1e-10)


def interpolate(rows, r):
    if not rows or not rows[0][0] <= r <= rows[-1][0]:
        return None
    for (x, a), (y, b) in zip(rows, rows[1:]):
        if x <= r <= y:
            return a+(b-a)*(r-x)/(y-x)
    return rows[-1][1]


def paper_rows():
    path = HERE.parent / "results/kimble-crosscheck-20261214/original.csv"
    result = {str(fig): [] for fig, _, _ in FIGURES}
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            if row["figure"] in result and row["series"] == "pure":
                result[row["figure"]].append((float(row["x"]), float(row["paper"])))
    return {k: sorted(v) for k, v in result.items()}


def span(values):
    return [min(values), max(values)] if values else None


def summarize(samples, q, cut, readings):
    lo, hi = applicable_interval(q)
    points, failures, gaps, paper_gaps = [], [], [], []
    for index, sample in enumerate(samples):
        d = delta(sample["projections"], sample["q"])
        r = sample["r"]
        bound = boundary.value(q, r, cut) if lo <= r <= hi else None
        paper = interpolate(readings, r)
        point = dict(index=index, p=sample["p"], q=sample["q"], r=r, delta=d,
                     theoretical_bound=bound,
                     delta_minus_bound=None if bound is None else d-bound,
                     paper_digitized_bound=paper,
                     delta_minus_paper=None if paper is None else d-paper)
        if bound is not None:
            gaps.append(d-bound)
        if paper is not None:
            paper_gaps.append(d-paper)
        reasons = []
        if abs(sample["q"]-q) > Q_TOL:
            reasons.append("q_error")
        if bound is not None and d-bound < -DELTA_TOL:
            reasons.append("below_theory")
        if paper is not None and d-paper < -DELTA_TOL:
            reasons.append("below_digitized_paper")
        if reasons:
            failures.append(dict(point, reasons=reasons, projections=sample["projections"]))
        points.append(point)
    # Evenly spaced acquisition indices, never chosen for agreement with bounds.
    n_rep = min(50, len(points))
    representatives = [points[i*len(points)//n_rep] for i in range(n_rep)]
    checked = [p for p in points if p["theoretical_bound"] is not None]
    # Ten equal r bins report finite coverage, not a claim of dense coverage.
    bins = [0]*10
    for point in checked:
        bins[min(9, int(10*(point["r"]-lo)/(hi-lo)))] += 1
    return dict(count=len(samples), ranges={k: span([p[k] for p in points])
                                          for k in ("p", "q", "r", "delta")},
                max_q_error=max(abs(p["q"]-q) for p in points),
                applicable_r_interval=[lo, hi], theory_checked=len(checked),
                applicable_r_bin_counts=bins,
                empty_r_bins=[[lo+i*(hi-lo)/10, lo+(i+1)*(hi-lo)/10]
                              for i, size in enumerate(bins) if not size],
                theory_uncovered=len(points)-len(checked),
                uncovered_r_range=span([p["r"] for p in points if p["theoretical_bound"] is None]),
                delta_minus_bound_range=span(gaps),
                below_bound_count=sum(g < -1e-12 for g in gaps),
                paper_checked=len(paper_gaps), paper_uncovered=len(points)-len(paper_gaps),
                delta_minus_paper_range=span(paper_gaps),
                failures=failures, failure_count=len(failures),
                representatives=representatives)


def run(count=1000, seed=SEED):
    if count < 1:
        raise ValueError("count must be positive")
    rng = random.Random(seed)
    readings = paper_rows()
    figures = {}
    for fig, q, cut in FIGURES:
        # No original.csv data is passed to either state generator.
        pure_samples = [pure(rng, q, cut) for _ in range(count)]
        mixed_samples = [mixed(rng, q, cut) for _ in range(count)]
        figures[str(fig)] = dict(q=q, partition=cut,
            pure=summarize(pure_samples, q, cut, readings[str(fig)]),
            mixed=summarize(mixed_samples, q, cut, readings[str(fig)]))
    return dict(paper="arXiv:0903.0851v1 §III Eqs.(17),(18),(21), Figs.4–8",
        seed=seed, samples_per_kind_per_figure=count, total_samples=10*count,
        tolerances=dict(q=Q_TOL, delta_below_bound=DELTA_TOL),
        model="A tensor B; each block vacuum plus its single-excitation sector; complex amplitudes; all partitions",
        sampling="Local finite sampling: uniform feasible x; complex Gaussian normalized directions; binary mixtures with bracketing component q_i and solved weight. No training, optimization or best-run selection.",
        comparison="Existing theoretical extremal-family boundaries; original.csv pure-boundary readings used only for post-sampling linear interpolation within their r range. Differences are scatter minus boundary, not paired author scatter errors.",
        limitations=["Author code not confirmed by prior search; author distribution, seed and sample count unavailable; cannot reproduce author point density or prove a global bound.",
            "Only specified vacuum-plus-single block product families and binary mixtures, not arbitrary multi-component mixed states.",
            "For q<=0.5 the existing boundary covers the low-r branch only; high-r samples are retained and marked uncovered. For q>0.5 the p=0 endpoint is excluded as in the existing implementation.",
            "Finite random draws do not cover every r interval or boundary extremum; no inference about unsampled states.",
            "At most 100 representative scatter points per figure (50 per kind); all tolerance failures retained separately without truncation; rerun seed for other points.",
            "Digitized values have limited graphical precision; interpolation is a secondary comparison, not a new theoretical bound."],
        figures=figures)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
