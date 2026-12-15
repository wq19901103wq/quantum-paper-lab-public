"""Exact conservative inversion of full-target supply bounds; Python 3.11."""

import argparse
import csv
import json
from collections import Counter
from decimal import Decimal
from functools import lru_cache
from math import comb, isqrt
from pathlib import Path

GRID = 10000
SCALE = 10**12
QMAX = 25
PAPER = ((20, 15, "8.10", "16.8"), (40, 32, "7.60", "15.7"), (60, 45, "9.40", "19.2"))


def binomial_tail(n, k, a, b=GRID):
    """Exact numerator over b**n for p=a/b."""
    if not 0 <= a <= b:
        raise ValueError("invalid probability")
    den = b**n
    if k <= 0:
        return den, den
    if k > n or a == 0:
        return 0, den
    if a == b:
        return den, den
    c = b - a
    # Sum the shorter tail using an integer recurrence.
    if k <= n - k + 1:
        term, total = c**n, 0
        for j in range(k):
            total += term
            if j + 1 < k:
                term = term * (n - j) * a // ((j + 1) * c)
        return den - total, den
    term = comb(n, k) * a**k * c ** (n - k)
    total = term
    for j in range(k, n):
        term = term * (n - j) * a // ((j + 1) * c)
        total += term
    return total, den


def neighborhoods(w, h):
    lo = (w - h) // 2
    hi = lo + h - 1
    hist = Counter(
        max(lo - x, 0, x - hi) ** 2 + max(lo - y, 0, y - hi) ** 2
        for x in range(w)
        for y in range(w)
    )
    total, out = 0, []
    for q in range(QMAX + 1):
        total += hist[q]
        out.append(total)
    return out


def conditional_cdf(w, h, ns, a):
    """E_q implies acceptance; ratio is exact before outward quantization."""
    k, nall = h * h, w * w
    if a == 0:  # p->0 given total>=k: uniform k-subset.
        den = comb(nall, k)
        values = [(comb(n, k) * SCALE + den - 1) // den for n in ns]
    else:
        an, ad = binomial_tail(nall, k, a)
        values = []
        for n in ns:
            num, den = binomial_tail(n, k, a)
            top, bottom = num * ad * SCALE, den * an
            values.append(min(SCALE, (top + bottom - 1) // bottom))
    # Tail cap gives a smaller cost variable, hence a larger event probability.
    values[-1] = SCALE
    return values


def frames(q):
    t = isqrt(64 * q)
    return t + (t * t < 64 * q)


def distribution(cdf, cost):
    pmf, prev = Counter(), 0
    for q, value in enumerate(cdf):
        pmf[cost(q)] += value - prev
        prev = value
    return {c: p for c, p in pmf.items() if p}


def convolution(pmf, cap, trials=20):
    dp = [0] * (cap + 1)
    dp[0] = 1
    for _ in range(trials):
        nxt = [0] * (cap + 1)
        for cost, mass in pmf.items():
            for s in range(cap - cost + 1):
                if dp[s]:
                    nxt[s + cost] += dp[s] * mass
        dp = nxt
    return sum(dp), SCALE**trials


def budgets(d, t):
    # Strict T endpoint, while floor(distance) permits a weak inclusive cap.
    end = 20 * (Decimal(t) + Decimal(".05"))
    tc = int(end) - int(end == int(end))
    dc = int(20 * (Decimal(d) + Decimal(".005")))
    return dc, tc


def bounds(w, h, d, t, a, ns=None):
    cdf = conditional_cdf(w, h, neighborhoods(w, h) if ns is None else ns, a)
    dc, tc = budgets(d, t)
    pd = convolution(distribution(cdf, lambda q: isqrt(16 * q)), dc)
    pt = convolution(distribution(cdf, frames), tc)
    return pd[0], pt[0], pd[1]


def fraction(num, den):
    return {"numerator": str(num), "denominator": str(den)}


def invert(w, h, d, t):
    ns = neighborhoods(w, h)

    @lru_cache(None)
    def evaluate(a):
        return bounds(w, h, d, t, a, ns)

    def excluded(a):
        pd, pt, den = evaluate(a)
        return 20 * min(pd, pt) < den

    low, high = 0, GRID
    if not excluded(low):
        raise ArithmeticError("zero-limit not excluded: no positive lower bound")
    if excluded(high):
        raise ArithmeticError("p=1 unexpectedly excluded")
    while high - low > 1:
        mid = (low + high) // 2
        if excluded(mid):
            low = mid
        else:
            high = mid
    lp, lt, den = evaluate(low)
    hp, ht, _ = evaluate(high)
    bp, bt, _ = evaluate(7500)
    row = dict(
        scenario=f"{w}x{w}-to-{h}x{h}",
        paper_distance_um=float(d),
        paper_T=float(t),
        necessary_p_strictly_above=low / GRID,
        bound_crossing_upper=high / GRID,
        lower_minus_075=(low - 7500) / GRID,
        baseline_075_excluded=20 * min(bp, bt) < den,
        joint_upper_at_075=float(Decimal(min(bp, bt)) / Decimal(den)),
    )
    detail = dict(
        scenario=row["scenario"],
        neighborhood_counts=ns,
        distance_sum_cap=budgets(d, t)[0],
        T_sum_cap=budgets(d, t)[1],
        lower_grid_index=low,
        upper_grid_index=high,
        lower_joint_upper=fraction(min(lp, lt), den),
        upper_joint_upper=fraction(min(hp, ht), den),
        baseline_distance_upper=fraction(bp, den),
        baseline_T_upper=fraction(bt, den),
    )
    return row, detail


def run():
    pairs = [invert(*config) for config in PAPER]
    return dict(
        scope="Necessary loading bounds only; paper not reproduced",
        model=dict(
            spacing_um=4,
            step_um=0.5,
            accepted="total >= H^2",
            target="floor centered",
            samples=20,
            distance_lower_grid_um=1,
            q_cap=QMAX,
            cdf_scale=SCALE,
            p_grid_denominator=GRID,
            joint_event="both means strictly below printed upper endpoints",
            criterion="upper probability >= 1/20",
            method="full target supply; exact integer arithmetic",
            training_budget=0,
            selection="none",
        ),
        summary=[p[0] for p in pairs],
        bounds=[p[1] for p in pairs],
        common_loading_rate_excluded=False,
        limitation="No sufficient matching bound or full printing-window probability",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with args.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["summary"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["summary"])


if __name__ == "__main__":
    main()
