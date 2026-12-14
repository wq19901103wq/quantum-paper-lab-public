"""RLIonS Table II shortest budget (0.1 s) reorder distribution.

Archive analysis of the *0.1 s row only* of Schier et al. RLIonS Table II
(arXiv:2605.22463v1, author commit 0ff54cb1252b3fda1a7024ac42c8ca355c486d01).
The inputs are the released compiler logs
``Data/qv6_long/rlions/long-qv6-qvls_x_50_b_fd_l4.csv`` and the per-problem
SAT optima in ``Data/qv6_long/sat/{problem_name}.json``.  Times are author
recorded compile times, not a local benchmark.

Selection rule used by the author table (one shuffled resample)
------------------------------------------------------------------------
For one problem, the rows are shuffled without replacement.  The first row is
always taken; a following row is taken only while the cumulative time stays
strictly below the budget; among the taken rows the one with the fewest steps
is the outcome of that resample.  The gap is ``outcome steps - SAT optimal``.
Each problem contributes 50 independent resamples, and the table aggregates
100 problems (5000 events).

The released minimum recorded time is ~0.0378 s, so *at most two* rows can
fall strictly under 0.1 s.  The per-problem gap distribution therefore equals
the exact counting over ordered (first, second) row pairs, which this script
evaluates in O(n log n) (sort by time + a Fenwick tree over the steps/tie
order) instead of O(n^2).  The four categories are gap 0 / 1 / 2 / >2 and the
per-problem integer pair histogram is the full step-difference distribution.

Aggregates
----------
Mean and variance of each category count and of the average gap follow from
the per-problem probabilities exactly.  Marginal 95% intervals of the four
category proportions come from an exact Poisson-binomial convolution
(50 resamples per problem, 100 independent problems).  The 95% interval of
the average gap uses the exact total-gap-sum convolution when feasible
(numpy is used when importable, otherwise a small pure-stdlib exact path is
attempted); otherwise it falls back to a normal approximation on the exact
mean/std and the approximation is checked against the exact category-count
distributions.  Intervals describe only the reshuffle randomness of the
archived rows.

Replay
------
``--replay existing.json`` reuses the per-problem integer distributions stored
in an existing metrics file and recomputes the whole aggregate without reading
the upstream data.

This is an archived-data reanalysis; it is neither a new policy run, a new
compilation, nor a full-paper reproduction (``paper_reproduced=false``).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from fractions import Fraction
from pathlib import Path

BUDGET = 0.1
RESAMPLES = 50
CSV_OLD_SHA256 = "961fd5233acdcd3b4ba3e57d09fd02ed1ea9485adbeb96e8ada7ed8751eb19a3"
EXPECTED_MIN_TIME = 0.0378499031066894

PAPER_PCT = (47.24, 36.28, 14.66, 1.82)
PAPER_AVG = 0.71
OLD_LOCAL_PCT = (47.26, 36.00, 14.50, 2.24)
OLD_LOCAL_AVG = 0.72

METRICS_KEYS = ("Opt. Gap 0", "Opt. Gap 1", "Opt. Gap 2", "Opt. Gap > 2",
                "Avg. Opt. Gap")
SHARE_TOL = Fraction("0.005")      # percentage points, original tolerance
AVG_TOL = Fraction("0.005")        # steps, original tolerance
CATEGORY_CODES = ("0", "1", "2", ">2")

# Pure-stdlib exact total-gap-sum convolution is only used for small degrees.
STDLIB_DEGREE_LIMIT = 2000


class Fenwick:
    """1-indexed Fenwick sum over the steps/tie positions."""

    __slots__ = ("n", "bit")

    def __init__(self, n):
        self.n = n
        self.bit = [0] * (n + 1)

    def add(self, i, delta):
        n, bit = self.n, self.bit
        while i <= n:
            bit[i] += delta
            i += i & -i

    def prefix(self, i):
        s, bit = 0, self.bit
        while i > 0:
            s += bit[i]
            i -= i & -i
        return s


def pair_count_histogram(times, steps, opt, budget=BUDGET):
    """Exact integer gap histogram over ordered (first-row, second-row) pairs.

    Valid because the 0.1 s budget can include at most two rows (guarded by the
    three-smallest-times check).  Returns ``(hist, denominator)`` with
    ``hist[gap]`` counting the ordered pairs ``(a, b)``, ``a != b``, whose
    selected result has this gap and ``denominator == n * (n - 1)`` for n >= 2.
    """
    n = len(times)
    if any(not math.isfinite(t) or t <= 0 for t in times):
        raise ValueError("invalid compile time")
    if n == 0:
        raise ValueError("problem with no rows")
    if n == 1:
        gap = steps[0] - opt
        if gap < 0:
            raise ValueError(f"negative gap {gap} (steps {steps[0]} < opt {opt})")
        return {gap: 1}, 1
    if n >= 3:
        t3 = sorted(times)[:3]
        if t3[0] + t3[1] + t3[2] < budget:
            raise ValueError(
                "three rows can fit strictly under the budget; the exact "
                "two-row counting precondition is violated")

    time_order = sorted(range(n), key=lambda i: (times[i], i))
    tie_order = sorted(range(n), key=lambda i: (steps[i], i))
    pos = [0] * n
    for p, row in enumerate(tie_order):
        pos[row] = p

    fen = Fenwick(n)
    hist = {}
    end_ptr = 0
    for a_idx, a in enumerate(time_order):
        # time window: rows with first time + second time < budget (strict)
        while end_ptr > 0 and times[a] + times[time_order[end_ptr - 1]] >= budget:
            end_ptr -= 1
            fen.add(pos[time_order[end_ptr]] + 1, -1)
        while end_ptr < n and times[a] + times[time_order[end_ptr]] < budget:
            fen.add(pos[time_order[end_ptr]] + 1, 1)
            end_ptr += 1

        in_window = 1 if a_idx < end_ptr else 0
        in_window_partners = end_ptr - in_window
        out_of_budget = (n - 1) - in_window_partners
        gap_a = steps[a] - opt
        if gap_a < 0:
            raise ValueError(f"negative gap {gap_a} (steps {steps[a]} < opt {opt})")
        if out_of_budget:
            # order pair (a, b) with t_a + t_b >= budget: only the first row is
            # selected, so the result is s_a for every such b.
            hist[gap_a] = hist.get(gap_a, 0) + out_of_budget
        before = fen.prefix(pos[a] + 1)          # rows <= a in tie order
        c_gt = fen.prefix(n) - before            # in-window rows > a
        if c_gt:
            # in-budget pairs where a is the smaller (steps, index) partner:
            # the whole unordered pair is counted once here, contributing 2 to
            # the ordered-pair histogram at the minimum steps.
            hist[gap_a] = hist.get(gap_a, 0) + 2 * c_gt
    return hist, n * (n - 1)


def problem_distribution(times, steps, opt, budget=BUDGET):
    """Full per-problem distribution structure used by the aggregate/replay."""
    hist, denominator = pair_count_histogram(times, steps, opt, budget)
    total = sum(hist.values())
    if total != denominator:
        raise ValueError(f"pair histogram totals {total} != {denominator}")
    frac = {g: Fraction(c, denominator) for g, c in hist.items()}
    p0 = frac.get(0, Fraction(0))
    p1 = frac.get(1, Fraction(0))
    p2 = frac.get(2, Fraction(0))
    p3 = sum(v for g, v in frac.items() if g > 2)
    return {
        "n_rows": len(times),
        "optimal": int(opt),
        "denominator": int(denominator),
        "pair_count": {str(g): int(c) for g, c in sorted(hist.items())},
        "prob": {str(g): float(p) for g, p in sorted(frac.items())},
        "prob_frac": {str(g): f"{p.numerator}/{p.denominator}"
                      for g, p in sorted(frac.items())},
        "category_prob": [float(p0), float(p1), float(p2), float(p3)],
    }


def aggregate_stats(per_problem, resamples=RESAMPLES):
    """Exact expectation/variance of the category counts and average gap.

    Returns a dict of floats plus exact ``*_frac`` strings.  ``dist_by_cat``
    (float per-problem category probabilities) is returned separately for the
    exact Poisson-binomial marginal convolution.
    """
    n_prob = len(per_problem)
    if n_prob == 0:
        raise ValueError("no problems")
    n_events = n_prob * resamples

    exp_count = [Fraction(0) for _ in range(4)]
    var_count = [0.0] * 4
    dist_by_cat = [[], [], [], []]
    gap_expect_sum = Fraction(0)
    gap_var_sum = 0.0
    for pp in per_problem:
        den = pp["denominator"]
        frac = {int(g): Fraction(c, den) for g, c in pp["pair_count"].items()}
        cats = (frac.get(0, Fraction(0)), frac.get(1, Fraction(0)),
                frac.get(2, Fraction(0)),
                sum(v for g, v in frac.items() if g > 2))
        for c, pc in enumerate(cats):
            exp_count[c] += resamples * pc
            p = float(pc)
            dist_by_cat[c].append(p)
            var_count[c] += resamples * p * (1.0 - p)
        ei = sum(Fraction(g) * p for g, p in frac.items())
        gap_expect_sum += ei
        ef = float(ei)
        e2f = sum(g * g * float(p) for g, p in frac.items())
        gap_var_sum += resamples * (e2f - ef * ef)

    exp_pct_frac = [100 * c / n_events for c in exp_count]
    std_pct = [100.0 * math.sqrt(v) / n_events for v in var_count]
    mean_avg = gap_expect_sum / n_prob
    var_avg = gap_var_sum / (n_events * n_events)
    std_avg = math.sqrt(var_avg)

    aggregate = {
        "n_problems": n_prob,
        "n_events": n_events,
        "expected_count": [float(c) for c in exp_count],
        "expected_percent": [float(p) for p in exp_pct_frac],
        "expected_percent_frac": [f"{p.numerator}/{p.denominator}"
                                  for p in exp_pct_frac],
        "std_percent": std_pct,
        "expected_avg_gap": float(mean_avg),
        "expected_avg_gap_frac": f"{mean_avg.numerator}/{mean_avg.denominator}",
        "std_avg_gap": std_avg,
    }
    return aggregate, dist_by_cat


def _comb_row(resamples):
    return [math.comb(resamples, k) for k in range(resamples + 1)]


def poly_convolve(a, b):
    """Float polynomial product, skipping explicit zero coefficients."""
    out = [0.0] * (len(a) + len(b) - 1)
    for i, av in enumerate(a):
        if av == 0.0:
            continue
        oi = out
        for j, bv in enumerate(b):
            if bv == 0.0:
                continue
            oi[i + j] += av * bv
    return out


def _factor_binomial(p, resamples, comb):
    q = 1.0 - p
    return [comb[k] * p ** k * q ** (resamples - k) for k in range(resamples + 1)]


def exact_count_distributions(dist_by_cat, resamples=RESAMPLES):
    """Exact marginal Poisson-binomial polynomial for each category count."""
    comb = _comb_row(resamples)
    out = []
    for cat_probs in dist_by_cat:
        poly = [1.0]
        for p in cat_probs:
            fac = _factor_binomial(p, resamples, comb)
            poly = poly_convolve(poly, fac)
        out.append(poly)
    return out


def poly_mean_std(poly):
    mean = sum(d * poly[d] for d in range(len(poly)))
    var = sum((d - mean) ** 2 * poly[d] for d in range(len(poly)))
    return mean, math.sqrt(var)


def poly_quantiles(poly, quantiles=(0.025, 0.975)):
    """First index whose cumulative probability reaches each quantile."""
    result = {}
    cdf = 0.0
    j = 0
    for q in quantiles:
        while j < len(poly) and cdf < q:
            cdf += poly[j]
            j += 1
        result[q] = max(0, j - 1)  # j is the next unread coefficient
    return result


def category_intervals(polys, n_events):
    rows = []
    for c, poly in enumerate(polys):
        mean, std = poly_mean_std(poly)
        q = poly_quantiles(poly)
        rows.append({
            "category": CATEGORY_CODES[c],
            "mean_count": mean,
            "std_count": std,
            "ci95_count": [q[0.025], q[0.975]],
            "ci95_percent": [100.0 * q[0.025] / n_events,
                             100.0 * q[0.975] / n_events],
        })
    return rows


def poly_power(base, exp):
    """Binary-exponentiate a polynomial (float coefficients)."""
    out = [1.0]
    while exp:
        if exp & 1:
            out = poly_convolve(out, base)
        exp >>= 1
        if exp:
            base = poly_convolve(base, base)
    return out


def _per_problem_gap_lists(per_problem):
    """Per-problem [(gap_int, Fraction prob), ...] helper."""
    out = []
    for pp in per_problem:
        den = pp["denominator"]
        out.append([(int(g), Fraction(c, den)) for g, c in
                    sorted(pp["pair_count"].items(), key=lambda kv: int(kv[0]))])
    return out


def total_gap_distribution_stdlib(per_problem, resamples, max_degree):
    """Exact total-gap-sum polynomial in pure stdlib (gaps capped at `cap`)."""
    n_events = len(per_problem) * resamples
    cap = max_degree // n_events
    poly = [1.0]
    clipped_events = 0.0
    for items in _per_problem_gap_lists(per_problem):
        max_gap = min(max(g for g, _ in items), cap)
        gfac = [0.0] * (max_gap + 1)
        for g, pr in items:
            gg = g if g <= cap else cap
            if g > cap:
                clipped_events += float(pr) * resamples
            gfac[gg] += float(pr)
        base = gfac
        poly = poly_convolve(poly, poly_power(base, resamples))
        if len(poly) - 1 > max_degree:
            raise ValueError("total-gap degree exceeded max_degree")
    return poly, clipped_events


def total_gap_distribution_numpy(per_problem, resamples, max_degree):
    """Exact total-gap-sum polynomial via numpy.convolve (same capping)."""
    import numpy as np  # local import; only called when numpy is present
    n_events = len(per_problem) * resamples
    cap = max_degree // n_events
    poly = np.array([1.0])
    clipped_events = 0.0
    for items in _per_problem_gap_lists(per_problem):
        max_gap = min(max(g for g, _ in items), cap)
        gfac = np.zeros(max_gap + 1)
        for g, pr in items:
            gg = g if g <= cap else cap
            if g > cap:
                clipped_events += float(pr) * resamples
            gfac[gg] += float(pr)
        base = gfac
        gi = np.array([1.0])
        exp = resamples
        while exp:
            if exp & 1:
                gi = np.convolve(gi, base)
            exp >>= 1
            if exp:
                base = np.convolve(base, base)
        poly = np.convolve(poly, gi)
        if len(poly) - 1 > max_degree:
            raise ValueError("total-gap degree exceeded max_degree")
    return poly.tolist(), clipped_events


def avg_gap_distribution(per_problem, resamples, max_degree, use_numpy=None):
    """Return (poly_or_None, clipped_events, method).

    Exact total-gap-sum polynomial when feasible with the available backend;
    otherwise ``(None, 0.0, 'normal')`` so the caller falls back to the normal
    approximation on the exact mean/std.
    """
    n_events = len(per_problem) * resamples
    est_degree = resamples * sum(max(int(g) for g in pp["pair_count"])
                                 for pp in per_problem)
    if use_numpy is None:
        try:
            import numpy as np  # noqa: F401
            use_numpy = True
        except ImportError:
            use_numpy = False
    if use_numpy:
        try:
            poly, clipped = total_gap_distribution_numpy(per_problem, resamples,
                                                         max_degree)
            return poly, clipped, "numpy-exact"
        except Exception:
            return None, 0.0, "normal"
    if est_degree <= STDLIB_DEGREE_LIMIT:
        poly, clipped = total_gap_distribution_stdlib(per_problem, resamples,
                                                      max_degree)
        return poly, clipped, "stdlib-exact"
    return None, 0.0, "normal"


def avg_gap_ci(aggregate, poly, poly_method=None):
    """95% interval of the average gap: exact poly when present else normal."""
    mean = aggregate["expected_avg_gap"]
    std = aggregate["std_avg_gap"]
    n_events = aggregate["n_events"]
    if poly is not None:
        q = poly_quantiles(poly)
        return {
            "method": poly_method or "exact",
            "mean_steps": mean,
            "std_steps": std,
            "ci95_steps": [q[0.025] / n_events, q[0.975] / n_events],
        }
    z = 1.959963984540054
    return {
        "method": "normal approximation",
        "mean_steps": mean,
        "std_steps": std,
        "ci95_steps": [mean - z * std, mean + z * std],
    }


def build_cells(expected_percent_frac, expected_avg_frac):
    """Five comparison cells for the 0.1 s row (original tolerances)."""
    cells = []
    for i, key in enumerate(METRICS_KEYS):
        if key.startswith("Avg"):
            exp = expected_avg_frac
            paper = Fraction(str(PAPER_AVG))
            old = Fraction(str(OLD_LOCAL_AVG))
            tol = AVG_TOL
        else:
            exp = Fraction(str(expected_percent_frac[i]))
            paper = Fraction(str(PAPER_PCT[i]))
            old = Fraction(str(OLD_LOCAL_PCT[i]))
            tol = SHARE_TOL
        cells.append({
            "row": 0,
            "method": "RLIonS (ours)",
            "seconds": 0.1,
            "metric": key,
            "paper": float(paper),
            "actual": float(exp),
            "old_local": float(old),
            "delta_paper": float(exp - paper),
            "delta_old_local": float(exp - old),
            "within_paper": abs(exp - paper) <= tol,
            "within_old_local": abs(exp - old) <= tol,
        })
    return cells


def _finite(value):
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite(v) for v in value.values())
    if isinstance(value, list):
        return all(_finite(v) for v in value)
    return True


def build_metrics(per_problem, args, extra):
    resamples = args.resamples
    n_events = len(per_problem) * resamples
    aggregate, dist_by_cat = aggregate_stats(per_problem, resamples)
    polys = exact_count_distributions(dist_by_cat, resamples)
    cat_intervals = category_intervals(polys, n_events)
    # A single marginal tail, conditional on the released per-problem logs.
    tail_limit = int(Fraction(str(PAPER_PCT[3])) * n_events / 100)
    cat_intervals[3]["probability_at_or_below_paper"] = math.fsum(
        polys[3][:tail_limit + 1])
    # quality check: normal vs exact across the four category margins
    normal_check = []
    for c, poly in enumerate(polys):
        mean, std = poly_mean_std(poly)
        z = 1.959963984540054
        norm_ci = [mean - z * std, mean + z * std]
        exact_ci = cat_intervals[c]["ci95_count"]
        normal_check.append({
            "category": CATEGORY_CODES[c],
            "exact_ci95_count": exact_ci,
            "normal_ci95_count": [norm_ci[0], norm_ci[1]],
            "max_abs_diff_count": max(abs(norm_ci[0] - exact_ci[0]),
                                      abs(norm_ci[1] - exact_ci[1])),
        })
    max_norm_diff = max(rc["max_abs_diff_count"] for rc in normal_check)

    poly, clipped_events, method = avg_gap_distribution(
        per_problem, resamples, args.exact_max_degree)
    if clipped_events:
        raise ValueError("increase --exact-max-degree to avoid truncation")
    avg = avg_gap_ci(aggregate, poly, method)

    cells = build_cells(aggregate["expected_percent_frac"],
                        Fraction(aggregate["expected_avg_gap_frac"]))
    metrics = {
        "scope": "Schier et al. RLIonS Table II 0.1 s row: archive reorder "
                 "distribution and reshuffle-randomness intervals",
        "paper_reproduced": False,
        "selection_rule": "first row always; later rows only while cumulative "
                          "time strictly < budget; choose the fewest steps",
        "budget_seconds": args.budget,
        "resamples_per_problem": resamples,
        "num_problems": len(per_problem),
        "num_events": n_events,
        "at_most_two_rows": True,
        "minimum_row_time_seconds": extra.get("minimum_row_time"),
        "min_time_expected_seconds": EXPECTED_MIN_TIME,
        "time_semantics": "author recorded compile times; not a local benchmark",
        "method": "exact ordered-without-replacement counting over the first "
                  "two selectable rows (O(n log n)), then an independent "
                  "50x100 resample convolution",
        "category_marginal_ci_method": "exact Poisson-binomial convolution",
        "avg_gap_ci_method": avg["method"],
        "avg_gap_clipped_events": clipped_events,
        "quality_check": {
            "normal_vs_exact_category_margins": normal_check,
            "max_abs_diff_count": max_norm_diff,
            "note": "when avg_gap_ci_method=normal, the normal approximation "
                    "is assessed against the exact category margins above",
        },
        "per_problem": per_problem,
        "aggregate": dict(aggregate, category_intervals=cat_intervals,
                          avg_gap_interval={
                              "method": avg["method"],
                              "mean_steps": avg["mean_steps"],
                              "std_steps": avg["std_steps"],
                              "ci95_steps": avg["ci95_steps"],
                          }),
        "comparison": {
            "paper": list(PAPER_PCT) + [PAPER_AVG],
            "old_local": list(OLD_LOCAL_PCT) + [OLD_LOCAL_AVG],
            "tolerance": {"percent": 0.005, "avg_steps": 0.005},
            "cells": cells,
            "matched_paper": sum(c["within_paper"] for c in cells),
            "matched_old_local": sum(c["within_old_local"] for c in cells),
            "total": len(cells),
        },
    }
    metrics["metadata"] = dict(extra.get("metadata", {}))
    if not _finite(metrics):
        raise ValueError("non-finite values produced")
    return metrics


def read_upstream(upstream, budget, allow_sha_mismatch=False):
    """Load the author CSV and SAT optima, return (per_problem, extra)."""
    upstream = Path(upstream)
    csv_path = upstream / "Data" / "qv6_long" / "rlions" / \
        "long-qv6-qvls_x_50_b_fd_l4.csv"
    raw = csv_path.read_bytes()
    data_sha = hashlib.sha256(raw).hexdigest()
    matches_prior = data_sha == CSV_OLD_SHA256
    if not matches_prior and not allow_sha_mismatch:
        raise ValueError(
            f"CSV sha256 {data_sha} does not match the archived "
            f"{CSV_OLD_SHA256}; pass --allow-sha-mismatch only if you "
            "verified the new file byte-for-byte")

    problems = {}
    with csv_path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            solved = row["solved"].strip()
            if solved[:1].lower() not in ("t", "1"):
                raise ValueError("the archive is expected to have solved=True "
                                 "for every row")
            pname = row["problem_name"]
            problems.setdefault(pname, []).append(
                (float(row["time"]), int(row["steps"])))
    sat_dir = upstream / "Data" / "qv6_long" / "sat"
    per_problem = []
    min_time = min(r[0] for rows in problems.values() for r in rows)
    for pname in sorted(problems):
        rows = problems[pname]
        sat = json.loads((sat_dir / f"{pname}.json").read_text(encoding="utf-8"))
        opt = len(sat["compiler_movements"])
        pp = problem_distribution([r[0] for r in rows], [r[1] for r in rows],
                                  opt, budget)
        pp["problem"] = pname
        per_problem.append(pp)
    if matches_prior and (len(per_problem) != 100 or sum(p["optimal"] for p in per_problem) != 4852):
        raise ValueError("unexpected QV problem set or SAT optimum total")
    if matches_prior and abs(min_time - EXPECTED_MIN_TIME) > 1e-12:
        raise ValueError(f"minimum row time {min_time} differs from the "
                         f"archived {EXPECTED_MIN_TIME}")

    # A source archive may sit below the local research Git repository.
    # Record the source revision separately from the input checksums.
    commit = "0ff54cb1252b3fda1a7024ac42c8ca355c486d01" if matches_prior else None
    sat_hash = hashlib.sha256()
    for name in sorted(problems):
        sat_hash.update((sat_dir / f"{name}.json").read_bytes())
    if matches_prior and sat_hash.hexdigest() != "011ae62431df1e8b9c42f3430ab447b1c83f84aaa9d0609b712219cb567a32c1":
        raise ValueError("SAT inputs changed")
    extra = {
        "minimum_row_time": min_time,
        "at_most_two_rows": True,
        "metadata": {
            "upstream_commit": commit,
            "sat_sha256": sat_hash.hexdigest(),
            "data_sha256": data_sha,
            "data_sha256_matches_prior": matches_prior,
            "total_rows": sum(len(v) for v in problems.values()),
            "python": platform.python_version(),
        },
    }
    return per_problem, extra


def replay_per_problem(source):
    """Validate and rebuild per-problem distributions from a metrics dict."""
    per_problem = source.get("per_problem")
    if not isinstance(per_problem, list) or not per_problem:
        raise ValueError("source metrics has no per_problem integer "
                         "distributions")
    if any("pair_count" not in pp or "denominator" not in pp
           for pp in per_problem):
        raise ValueError("source metrics lacks per-problem pair_count/"
                         "denominator; it was not written by this script")
    pp_rebuilt = [dict(pp) for pp in per_problem]
    for pp in pp_rebuilt:
        den = pp["denominator"]
        counts = pp["pair_count"]
        if den <= 0 or any(type(c) is not int or c < 0 for c in counts.values()) or sum(counts.values()) != den:
            raise ValueError("inconsistent ordered pair counts")
        tail = tuple(g for g in pp["pair_count"] if int(g) > 2)
        pp["category_prob"] = [
            float(Fraction(sum(counts.get(g, 0) for g in grp), den))
            for grp in (("0",), ("1",), ("2",), tail)
        ]
    return pp_rebuilt


def _round(value):
    if isinstance(value, float):
        return round(value, 8)
    return value


def write_outputs(metrics, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, indent=2,
                                      ensure_ascii=False) + "\n",
                           encoding="utf-8")
    csv_path = output_path.parent / "comparison.csv"
    cells = metrics["comparison"]["cells"]
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["row", "method", "seconds", "metric", "paper",
                        "actual", "old_local", "delta_paper",
                        "delta_old_local", "within_paper", "within_old_local"])
        for c in cells:
            writer.writerow([c["row"], c["method"], c["seconds"], c["metric"],
                            _round(c["paper"]), _round(c["actual"]),
                            _round(c["old_local"]),
                            _round(c["delta_paper"]),
                            _round(c["delta_old_local"]),
                            str(c["within_paper"]),
                            str(c["within_old_local"])])
    return csv_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path,
                        help="author repository root (Data/... layout)")
    parser.add_argument("--replay", type=Path,
                        help="existing metrics.json with per-problem integer "
                             "distributions; recompute without upstream data")
    parser.add_argument("--output", type=Path, required=True,
                        help="metrics.json path; comparison.csv is written in "
                             "the same directory")
    parser.add_argument("--budget", type=float, default=BUDGET)
    parser.add_argument("--resamples", type=int, default=None)
    parser.add_argument("--exact-max-degree", type=int, default=100_000,
                        help="cap on the exact total-gap-sum polynomial degree")
    parser.add_argument("--allow-sha-mismatch", action="store_true")
    args = parser.parse_args(argv)
    if bool(args.upstream) == bool(args.replay):
        parser.error("provide exactly one of --upstream or --replay")

    if args.budget != BUDGET or (args.resamples is not None and args.resamples <= 0):
        parser.error("expected a 0.1 s budget and positive resamples")
    extra = {"minimum_row_time": None, "metadata": {}}
    budget = args.budget
    if args.upstream:
        per_problem, extra = read_upstream(args.upstream, budget,
                                           args.allow_sha_mismatch)
        resamples = args.resamples if args.resamples is not None else RESAMPLES
    else:
        source = json.loads(Path(args.replay).read_text(encoding="utf-8"))
        per_problem = replay_per_problem(source)
        budget = source.get("budget_seconds", budget)
        resamples = args.resamples if args.resamples is not None else \
            source.get("resamples_per_problem", RESAMPLES)
        extra = {
            "minimum_row_time": source.get("minimum_row_time_seconds"),
            "metadata": {k: source.get("metadata", {}).get(k) for k in (
                "upstream_commit", "sat_sha256", "data_sha256",
                "data_sha256_matches_prior", "total_rows")},
        }
        extra["metadata"]["python"] = platform.python_version()
        if budget != BUDGET or resamples <= 0:
            parser.error("incompatible replay settings")
    args.budget = budget
    args.resamples = resamples

    metrics = build_metrics(per_problem, args, extra)
    csv_path = write_outputs(metrics, args.output)
    agg = metrics["aggregate"]
    print(json.dumps({
        "paper_reproduced": False,
        "expected_percent": agg["expected_percent"],
        "std_percent": agg["std_percent"],
        "avg_gap_expected": agg["expected_avg_gap"],
        "avg_gap_std": agg["std_avg_gap"],
        "avg_gap_ci95_steps": agg["avg_gap_interval"]["ci95_steps"],
        "avg_gap_ci_method": agg["avg_gap_interval"].get("method",
                              metrics["avg_gap_ci_method"]),
        "matched_paper": metrics["comparison"]["matched_paper"],
        "matched_old_local": metrics["comparison"]["matched_old_local"],
    }, ensure_ascii=False))
    print(f"comparison.csv -> {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
