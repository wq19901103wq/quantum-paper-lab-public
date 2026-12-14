"""Duan & Kimble (2003), PRL 90 253601.

Non-uniform 2M-path model: N photons each choose i.i.d. one of 2M paths with
arbitrary probabilities p_i.  Threshold detectors register a path at most once,
so a run succeeds only when all N photons are detected (efficiency eta) and
occupy N distinct paths.  Let the M horizontal paths have probabilities
a_1..a_M and the M vertical paths b_1..b_M, with A=sum(a), B=sum(b), A+B=1.

Exact joint probability of success with exactly k horizontal clicks

    P_k = eta^N * N! * e_k(a) * e_{N-k}(b),

where e_k is the degree-k elementary symmetric polynomial, and

    p_succ = eta^N N! e_N((a,b)),   p_en = p_succ - eta^N N!(e_N(a)+e_N(b)).

This module states and re-checks, with exact Fractions:

  1. Global upper bounds (grouped Maclaurin / symmetric polynomials)
      p_succ <= eta^N (2M)_N/(2M)^N
      p_en   <= eta^N N! [C(2M,N)-2C(M,N)]/(2^N M^N)
     for the two paper examples both attained if and only if all 2M paths are equal (uniform; no pulse
     intensity spread, no polarisation bias).  Hence any non-uniformity only
     lowers the no-collision probability and the entanglement probability.

  2. Binomial joint distribution is unreachable for N>=2.  The endpoint ratios are  P_0/P_1 = 1/N  and  P_N/P_{N-1} = 1/N  for a binomial,
     which require A/B >= M/(M-N+1) and A/B <= (M-N+1)/M simultaneously; the
     lower bound exceeds the upper bound, so the horizontal-click histogram can
     never be binomial, whatever pulse intensities or polarisation bias.

  3. Cross-validation: full enumeration over a probability grid of the simplex
     for small (N,M) shows the bounds are attained at the uniform point and
     that no grid point reproduces the binomial vector exactly.

Stdlib only (math + fractions + itertools).  Writes metrics.json and
comparison.csv next to --output, creating the parent directory.
"""
from __future__ import annotations

import argparse
import csv
import json
from fractions import Fraction
from itertools import combinations
from math import comb, factorial, perm
from pathlib import Path

# Analytic absolute tolerance for joint probabilities (inherited from duan-20261214).
TOL = Fraction(1, 10**10)

# Page 3 examples: N, M, eta (string), text p_succ, tolerance, text trials, tolerance.
EXAMPLES = [
    (10, 50, "0.70", 0.018, 0.0005, 56, 0.5),
    (5, 10, "0.20", 0.00019, 0.000005, 5400, 50),
]

# Small (N, M) cases for full-grid non-uniform enumeration (denom divisible by 2M
# so the uniform point lies on the grid).
ENUM_CASES = [(2, 1, 6), (2, 2, 4), (3, 2, 4), (3, 3, 6)]


def elementary(vals, k):
    """Exact elementary symmetric polynomial e_k over a non-negative Fraction vector."""
    if k == 0:
        return Fraction(1)
    total = Fraction(0)
    for s in combinations(range(len(vals)), k):
        p = Fraction(1)
        for i in s:
            p *= vals[i]
        total += p
    return total


def uniform_counts(n, m):
    """Number of labelled-photon assignments to distinct paths with k horizontal."""
    return [comb(n, k) * perm(m, k) * perm(m, n - k) for k in range(n + 1)]


def uniform_model(n, m, eta):
    """Uniform 2M-path model: paper (binomial) and direct-count quantities."""
    eta = Fraction(str(eta))
    denom = (2 * m) ** n
    counts = uniform_counts(n, m)
    si = Fraction(perm(2 * m, n), denom)          # no-collision fraction
    succ = si * eta**n                            # p_succ
    printed = [succ * Fraction(comb(n, k), 2**n) for k in range(n + 1)]
    direct = [eta**n * Fraction(c, denom) for c in counts]
    en_counted = sum(direct[1:-1])
    en_printed = succ * (1 - Fraction(2, 2**n))  # paper binomial p_en
    endpoint = eta**n * Fraction(perm(m, n), denom)
    return dict(
        eta=eta,
        si=si,
        succ=succ,
        counts=counts,
        printed=printed,
        direct=direct,
        en_counted=en_counted,
        en_printed=en_printed,
        endpoint=endpoint,
    )


def global_bounds(n, m, eta):
    """Analytic global upper bounds for p_succ and p_en (uniform is the argmax)."""
    eta = Fraction(str(eta))
    succ_ub = eta**n * Fraction(perm(2 * m, n), (2 * m) ** n)
    en_ub = eta**n * Fraction(
        factorial(n) * (comb(2 * m, n) - 2 * comb(m, n)), (2**n) * (m**n)
    )
    return succ_ub, en_ub


def joint_error_floor(n, m, target_success):
    """Lower bound max_k |P_k - target_success * C(n,k)/2^n| for arbitrary paths.

    If A >= B, Newton gives P_0 <= q P_1/n, including zero endpoints.
    Otherwise use the reflected pair. Compare both to the binomial target.
    """
    q = Fraction(max(m - n + 1, 0), m)
    return target_success * (1 - q) / (2**n * (1 + q / n))


def binomial_ratio_interval(n, m):
    """Necessary A/B interval for a binomial joint vector, from Newton's inequality.

    Binomial requires P_0/P_1 = 1/N and P_N/P_{N-1} = 1/N, i.e.
        e_N(b)/e_{N-1}(b) = A/N  ;  e_N(a)/e_{N-1}(a) = B/N.
    Newton gives e_N/e_{N-1} <= (group sum / M)(M-N+1)/N on each group, so
        A/B >= M/(M-N+1)  and  A/B <= (M-N+1)/M.
    Returns (lo, hi, empty, note)."""
    if m < n:
        return Fraction(1), Fraction(0), True, "endpoints vanish (M<N)"
    lo = Fraction(m, m - n + 1)
    hi = Fraction(m - n + 1, m)
    return lo, hi, lo > hi, "Newton inequality contradiction for N>=2"


def newton_ratio_ub(vals, k):
    """Newton/Maclaurin upper bound for e_k/e_{k-1} of a non-negative vector."""
    return sum(vals) / len(vals) * Fraction(len(vals) - k + 1, k)


def composition_points(npaths, denom):
    """All grid points (Fraction, step 1/denom) of the npaths-simplex."""
    points = []

    def rec(rem, cur, idx):
        if idx == npaths - 1:
            cur[idx] = rem
            points.append(tuple(Fraction(x, denom) for x in cur))
            return
        for x in range(rem + 1):
            cur[idx] = x
            rec(rem - x, cur[:], idx + 1)

    rec(denom, [0] * npaths, 0)
    return points


def enumeration_case(n, m, denom):
    """Exhaustive grid check of the bounds and of reachability of the binomial."""
    succ_ub, en_ub = global_bounds(n, m, Fraction(1))
    succ_ub_f, en_ub_f = float(succ_ub), float(en_ub)
    max_succ, max_en = Fraction(0), Fraction(0)
    min_mae = None
    for g in composition_points(2 * m, denom):
        a, b = g[:m], g[m:]
        succ = factorial(n) * elementary(g, n)
        en = sum(
            factorial(n) * elementary(a, k) * elementary(b, n - k)
            for k in range(1, n)
        )
        max_succ = max(max_succ, succ)
        max_en = max(max_en, en)
        if succ > 0:
            binom = [succ * Fraction(comb(n, k), 2**n) for k in range(n + 1)]
            actual = [
                factorial(n) * elementary(a, k) * elementary(b, n - k)
                for k in range(n + 1)
            ]
            mae = max(abs(binom[k] - actual[k]) for k in range(n + 1))
            if min_mae is None or mae < min_mae:
                min_mae = mae
    uniform_on_grid = denom % (2 * m) == 0
    return dict(
        n=n,
        m=m,
        denom=denom,
        grid=len(composition_points(2 * m, denom)),
        uniform_on_grid=uniform_on_grid,
        succ_max=float(max_succ),
        succ_ub=succ_ub_f,
        succ_delta=float(max_succ - succ_ub),
        succ_tight=uniform_on_grid and succ_ub == max_succ,
        en_max=float(max_en),
        en_ub=en_ub_f,
        en_delta=float(max_en - en_ub),
        en_tight=uniform_on_grid and en_ub == max_en,
        min_mae_binomial=(None if min_mae is None else float(min_mae)),
        binomial_unreachable=(min_mae is not None and min_mae > 0),
    )


def example_rows(n, m, eta):
    u = uniform_model(n, m, eta)
    succ_ub, en_ub = global_bounds(n, m, eta)
    lo, hi, empty, note = binomial_ratio_interval(n, m)
    base, = (x for x in EXAMPLES if (n, m, Fraction(str(eta))) == (x[0], x[1], Fraction(x[2])))
    text_p, tol_p = base[3], base[4]
    text_t, tol_t = base[5], base[6]
    rows = []
    for k in range(n + 1):
        delta = u["direct"][k] - u["printed"][k]
        rows.append(
            dict(
                kind="joint",
                n=n,
                m=m,
                eta=str(eta),
                k=k,
                item="P(k, success); k horizontal clicks",
                assignment_count=u["counts"][k],
                paper_value=float(u["printed"][k]),
                model_value=float(u["direct"][k]),
                delta=float(delta),
                text_value="",
                tolerance=float(TOL),
                within_tol=abs(delta) <= TOL,
                note="",
            )
        )
    # Analytic upper bounds compared with the reported text values.  delta is
    # model (this run) minus paper text; within_tol is |delta| <= paper tolerance.
    rows.extend(
        dict(
            kind="bound",
            n=n,
            m=m,
            eta=str(eta),
            k="",
            item=item,
            assignment_count="",
            paper_value=text_p,
            model_value=float(model),
            delta=float(model) - text_p,
            text_value=text_p,
            tolerance=tol_p,
            within_tol=abs(float(model) - text_p) <= tol_p,
            note=bn,
        )
        for item, model, bn in [
            ("p_succ_upper_bound", succ_ub,
             "diagnostic only: total success versus printed entanglement probability"),
            ("p_en_upper_bound", en_ub,
             "duan_paths.max excluding k=0,N; uniform attains"),
            ("p_en_paper_binomial", u["en_printed"],
             "paper formula p_succ*(1-2^{1-N})"),
        ]
    )
    # Mean number of trials (counts): 1/p_succ, 1/p_en(measured), 1/p_en(paper binomial).
    for item, val in [
        ("mean_trials_success", u["succ"]),
        ("mean_trials_entanglement", u["en_counted"]),
        ("mean_trials_paper_binomial", u["en_printed"]),
    ]:
        trials = float(1 / val)
        rows.append(dict(
            kind="trials",
            n=n,
            m=m,
            eta=str(eta),
            k="",
            item=item,
            assignment_count="",
            paper_value=text_t,
            model_value=trials,
            delta=trials - text_t,
            text_value=text_t,
            tolerance=tol_t,
            within_tol=abs(trials - text_t) <= tol_t,
            note="total success versus printed entanglement trials" if item == "mean_trials_success" else "",
        ))
    rows.append(
        dict(
            kind="impossibility",
            n=n,
            m=m,
            eta=str(eta),
            k="",
            item="A/B interval required for binomial",
            assignment_count="",
            paper_value="",
            model_value="",
            delta="",
            text_value="",
            tolerance="",
            within_tol="",
            note="A/B >= %s and A/B <= %s; impossible (needed for P_0/P_1=1/N, "
            "P_N/P_{N-1}=1/N). %s" % (lo, hi, note),
        )
    )
    return rows


def build_metrics():
    examples_out, csv_rows = [], []
    max_joint_error = 0.0
    joint_cases, joint_pass = 0, 0
    for n, m, eta, ptext, ptol, ttext, ttol in EXAMPLES:
        u = uniform_model(n, m, eta)
        succ_ub, en_ub = global_bounds(n, m, eta)
        rows = example_rows(n, m, eta)
        csv_rows.extend(rows)
        joint = [r for r in rows if r["kind"] == "joint"]
        joint_cases += len(joint)
        joint_pass += sum(1 for r in joint if r["within_tol"])
        max_joint_error = max(max_joint_error, max(abs(r["delta"]) for r in joint))
        lo, hi, empty, note = binomial_ratio_interval(n, m)
        examples_out.append(
            dict(
                n=n,
                m=m,
                eta=eta,
                text=dict(
                    p_en=ptext,
                    p_en_tol=ptol,
                    mean_trials=ttext,
                    mean_trials_tol=ttol,
                ),
                uniform_model=dict(
                    no_collision=float(u["si"]),
                    p_succ=float(u["succ"]),
                    p_en_direct=float(u["en_counted"]),
                    p_en_paper_binomial=float(u["en_printed"]),
                    endpoint_probability_each=float(u["endpoint"]),
                    mean_trials_success=float(1 / u["succ"]),
                    mean_trials_entanglement=float(1 / u["en_counted"]),
                ),
                upper_bounds=dict(
                    p_succ=float(succ_ub),
                    p_succ_attained_by_uniform=succ_ub == u["succ"],
                    p_en=float(en_ub),
                    p_en_attained_by_uniform=en_ub == u["en_counted"],
                    p_en_minus_paper_binomial=float(en_ub - u["en_printed"]),
                ),
                binomial_feasibility=dict(
                    A_over_B_lower=float(lo) if lo > 0 or hi < lo else None,
                    A_over_B_upper=float(hi),
                    joint_max_error_lower_bound=float(joint_error_floor(n, m, u["succ"])),
                    empty=empty,
                    note=note,
                ),
                joint=joint,
            )
        )
    enumeration = [enumeration_case(n, m, denom) for (n, m, denom) in ENUM_CASES]
    checks = {
        "joint_not_binomial": joint_pass == 0,
        "succ_uniform_optimal": all(
            e["upper_bounds"]["p_succ_attained_by_uniform"] for e in examples_out
        ),
        "en_uniform_optimal": all(
            e["upper_bounds"]["p_en_attained_by_uniform"] for e in examples_out
        ),
        "binomial_unreachable": all(e["binomial_feasibility"]["empty"] for e in examples_out)
        and all(c["binomial_unreachable"] for c in enumeration),
        "enumeration_bounds_hold": all(
            c["succ_max"] <= c["succ_ub"] + 1e-12 and c["en_max"] <= c["en_ub"] + 1e-12
            for c in enumeration
        ),
        "enumeration_bounds_tight_at_uniform": all(
            (not c["uniform_on_grid"]) or (c["succ_tight"] and c["en_tight"])
            for c in enumeration
        ),
    }
    metrics = dict(
        title="Duan-Kimble 2003: non-uniform 2M-path model — global bounds and "
        "binomial impossibility",
        paper="L.-M. Duan, H. J. Kimble, PRL 90, 253601 (2003), page 3, Fig. 2 model: "
        "eta^N (2M)_N/(2M)^N for p_succ and binomial joint C(N,k)/2^N.",
        model=(
            "independent identically distributed 2M path probabilities (arbitrary), "
            "threshold detectors count a path at most once, no dark counts, no extra "
            "photons, loss independent of polarisation"
        ),
        tolerance=float(TOL),
        examples=examples_out,
        joint_cases=joint_cases,
        joint_pass=joint_pass,
        max_joint_error=max_joint_error,
        enumeration=enumeration,
        checks=checks,
        sources=dict(
            text="DUAN_COMPARISON.md table (paper 0.018/0.00019, trials 56/5400)",
            reference_run="results/duan-20261214/metrics.json",
            formulas="DUAN_COMPARISON.md esp. eqs. for printed binomial and distinct-path counts",
        ),
        limits=[
            "Bounds are over arbitrary (non-uniform) 2M path probabilities; detection "
            "efficiency factors out as eta^N and does not change the maximiser.",
            "The A/B interval argument assumes P_0,P_1,P_{N-1},P_N > 0 (all these binomial "
            "joint probabilities are positive for a success probability > 0).",
            "Enumeration uses a finite grid (step 1/denom); it supports, does not by "
            "itself prove, the theorem (Newton's inequality is the proof).",
            "Only simulation, no hardware reproduction; no training, search or selection.",
        ],
        commands=[
            "python3 -B scripts/duan_paths.py --output results/duan-paths-20261215/metrics.json",
            "python3 -B -m unittest discover -s tests -p 'test_duan_paths.py'",
        ],
    )
    return metrics, csv_rows


def write_output(output, metrics, csv_rows):
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "kind", "n", "m", "eta", "k", "item", "assignment_count", "paper_value",
        "model_value", "delta", "text_value", "tolerance", "within_tol", "note",
    ]
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in csv_rows:
            writer.writerow({k: row.get(k, "") for k in fields})
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    print("wrote", output, "and", output.with_name("comparison.csv"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, required=True, help="path for metrics.json"
    )
    args = parser.parse_args()
    metrics, csv_rows = build_metrics()
    write_output(args.output, metrics, csv_rows)


if __name__ == "__main__":
    main()
