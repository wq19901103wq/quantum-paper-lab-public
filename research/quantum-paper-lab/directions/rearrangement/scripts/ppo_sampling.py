#!/usr/bin/env python3
"""Table 3: deterministic Chernoff bounds; Python 3.11 standard library only."""
import argparse
import csv
import json
import math
from pathlib import Path
from ppo_exact import PAPER_TABLE_3, PAPER_URL, exact_stats


def half_mgf(n, t, p=0.6):
    """Positive order-statistic DP, returning B mass, V/U marginals, short/lender.

    dp[k] sums exp(t*sum first min(k,m) distances) over prefixes with k
    atoms; k=m is retained until the next atom arrives. After that arrival
    the suffix integrates to one, so no occupied-site tail is enumerated.
    B=sum first m distances-C; short=sum all m-1 distances-C;
    lender=sum first m+1 distances-C+1.
    """
    h, m = n // 2, n // 5
    c = m * (m - 1) // 2
    q = 1 - p
    vs, us = [0.0] * (h + 1), [0.0] * (h + 1)
    short = lender = 0.0
    scale = math.exp(-t * c)
    for z, prob in ((0, q), (1, p)):
        dp = [0.0] * (m + 1)
        dp[z] = prob
        for d in range(1, h):
            nxt = [0.0] * (m + 1)
            e = math.exp(t * d)
            for k, weight in enumerate(dp):
                nxt[k] += weight * q
                if k < m:
                    w = weight * p * e
                    nxt[k + 1] += w
                    if k + 1 == m:
                        vs[d if z == 0 else 0] += w * scale
                else:
                    w = weight * p * scale
                    us[d + 1] += w
                    lender += w * math.exp(t * (d + 1))
            dp = nxt
        if z == 0:
            short += dp[m - 1] * scale
    return sum(vs), vs, us, short, lender


def reachable_mgf(n, t, p=0.6):
    """Unnormalised E[exp(t*D) 1[reachable]].

    In balanced halves, correction=max(0,Vl-Ur,Vr-Ul).
    U>V within each half, hence the two strictly positive events are disjoint.
    Independent V and U marginals suffice; their positive correction terms
    replace the corresponding uncorrected terms in Bmass**2.
    """
    b, vs, us, short, lender = half_mgf(n, t, p)
    correction = math.fsum(
        vweight * us[u] * math.expm1(-t * (v - u))
        for v, vweight in enumerate(vs) for u in range(v) if us[u])
    return math.fsum((b * b, 2 * correction, 2 * short * lender))


def mgf(n, t, conditional=False, p=0.6):
    reach = reachable_mgf(n, 0, p)
    value = reachable_mgf(n, t, p)
    return value / reach if conditional else value + (1 - reach)


def chernoff(n, threshold, conditional=False, episodes=1000):
    """Any evaluated t>=0 is valid; golden search affects tightness only."""
    reach = reachable_mgf(n, 0)
    def objective(t):
        value = reachable_mgf(n, t)
        value = value / reach if conditional else value + 1 - reach
        return episodes * (math.log(value) - t * threshold)
    # The fixed interval includes zero; never claim the exact infimum.
    lo, hi = 0.0, 0.02
    ratio = (math.sqrt(5) - 1) / 2
    a, b = hi - ratio * hi, ratio * hi
    fa, fb = objective(a), objective(b)
    candidates = [(0.0, 0.0), (objective(hi), hi)]
    for _ in range(48):
        candidates.extend(((fa, a), (fb, b)))
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi - ratio * (hi - lo)
            fa = objective(a)
        else:
            lo, a, fa = a, b, fb
            b = lo + ratio * (hi - lo)
            fb = objective(b)
    log_bound, t = min(candidates)
    # Small conservative floating-point slack, not interval arithmetic.
    log_bound = min(0.0, log_bound + 1e-7)
    return dict(t=t, log_upper_bound=log_bound,
                upper_bound=math.exp(log_bound))


def build():
    rows = []
    for n, ppo, ppo_std, astar, astar_std in PAPER_TABLE_3:
        stats = exact_stats(n)
        for conditional in (False, True):
            mean = stats["succ_mean" if conditional else "all_mean"]
            std = stats["succ_std" if conditional else "all_std"]
            bound = chernoff(n, astar - 0.5, conditional)
            rows.append(dict(sites=n, convention="reachable_only" if conditional else "failure_zero",
                             episodes=1000, paper_astar_mean=astar, paper_astar_std=astar_std,
                             rounding_threshold=astar - 0.5, exact_mean=mean, exact_std=std,
                             paper_minus_exact=astar-mean, sem=std/math.sqrt(1000),
                             reachable_rate=stats["reachable_rate"],
                             excluded_at_005=bound["upper_bound"] < 0.05,
                             excluded_bonferroni_8=bound["upper_bound"] < 0.05/8,
                             **bound))
    return dict(paper=PAPER_URL, source="v1 Table 3; configs/ppo-paper-v1.json",
                paper_reproduced=False, training_episodes=0,
                numerical_method="positive half DP; disjoint crossing correction; float64, not certified interval arithmetic",
                hypothesis="1000 iid shortest costs, separately for each convention",
                ppo_separate=[dict(sites=r[0], mean=r[1], std=r[2]) for r in PAPER_TABLE_3],
                ppo_note="Transcription only; no retraining or shortest-path distribution assumption.",
                sizes=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outdir", type=Path, required=True)
    args = ap.parse_args()
    result = build()
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    with (args.outdir / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(result["sizes"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["sizes"])
    print(json.dumps(result["sizes"], indent=2))


if __name__ == "__main__":
    main()
