#!/usr/bin/env python3
"""Duan–Kimble polarization-bias occupancy diagnostic (standard library)."""

import argparse, csv, json, math
from fractions import Fraction as F
from pathlib import Path

CASES = [
    (10, 50, F(7, 10), F(18, 1000), F(5, 10000), 56, F(1, 2)),
    (5, 10, F(1, 5), F(19, 100000), F(5, 1000000), 5400, 50),
]


def c(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0


def p(n, m, eta, t, endpoints=False):
    # Exact rational polynomial in t from direct distinct-path occupation counts.
    s = sum(
        F(math.factorial(n) * c(m, k) * c(m, n - k), m**n) * t**k * (1 - t) ** (n - k)
        for k in range(n + 1)
        if endpoints or 0 < k < n
    )
    return eta**n * s


def bisect_level(fn, level):
    lo, hi = F(0), F(1, 2)
    for _ in range(90):
        mid = (lo + hi) / 2
        if fn(mid) < level:
            lo = mid
        else:
            hi = mid
    return float((lo + hi) / 2)


def analyze(n, m, eta, target, ptol, mean, mtol):
    fn = lambda x: p(n, m, eta, x)
    peak = fn(F(1, 2))
    # Probability and reciprocal-mean intervals are both equivalent to a p interval.
    lower = max(target - ptol, F(1) / (mean + mtol))
    upper = min(target + ptol, F(1) / (mean - mtol))
    interval = None
    if lower <= upper and peak >= lower:
        left = bisect_level(fn, lower)
        if upper >= peak:
            interval = [left, 1 - left]
        else:
            right = bisect_level(fn, upper)
            interval = [[left, right], [1 - right, 1 - left]]
    at = p(n, m, eta, F(1, 2))
    inc = p(n, m, eta, F(1, 2), True)
    return dict(
        n=n,
        m=m,
        eta=float(eta),
        paper_p=float(target),
        p_tolerance=float(ptol),
        paper_mean=mean,
        mean_tolerance=float(mtol),
        uniform_p=float(at),
        uniform_mean=float(1 / at),
        p_global_max=float(peak),
        p_global_max_t=0.5,
        mean_at_max=float(1 / peak),
        printed_p=float(inc * (1 - F(2, 2**n))),
        printed_mean=float(1 / (inc * (1 - F(2, 2**n)))),
        common_t_interval=interval,
        all_h_same_endpoint_p=float(p(n, m, eta, F(1))),
        inclusive_endpoints_p=float(inc),
        inclusive_endpoints_mean=float(1 / inc),
        uniform_p_delta=float(at - target),
        uniform_mean_delta=float(1 / at - mean),
        p_bernstein_coefficients=[
            str(F(math.factorial(n) * c(m, k) * c(m, n - k), m**n * c(n, k)) * eta**n)
            if 0 < k < n
            else "0"
            for k in range(n + 1)
        ],
    )


def run():
    cases = [analyze(*x) for x in CASES]
    rows = []
    for r in cases:
        for key, label in [
            ("printed_p", "printed formula"),
            ("printed_mean", "printed mean attempts"),
            ("uniform_p", "uniform occupancy probability"),
            ("uniform_mean", "uniform mean attempts"),
            ("p_global_max", "biased global accepted-rate maximum"),
            ("inclusive_endpoints_p", "inclusive-endpoints diagnostic probability"),
        ]:
            val = r[key]
            paper = r["paper_p"] if "mean" not in key else r["paper_mean"]
            rows.append(
                dict(
                    n=r["n"],
                    m=r["m"],
                    metric=label,
                    paper=paper,
                    model=val,
                    delta=val - paper,
                    t_interval=json.dumps(r["common_t_interval"])
                    if key == "p_global_max"
                    else "",
                )
            )
    return dict(
        title="Duan–Kimble independent polarization-bias occupancy diagnostic",
        source="PRL 90, 253601 (2003), formal version p. 3 (two examples); pp. 3–4 protocol",
        model="Each photon independently chooses h with probability t and v with 1-t, then uniformly one of M pulses; path occupation must be distinct; all-h/all-v excluded for accepted rate; efficiency independent of polarization.",
        cases=cases,
        proof="After dividing by C(N,k), the internal Bernstein coefficients have ratio (M-k)/(M-N+k+1). Forward differences change sign once. Pairing mirrored terms of the derivative shows that it is positive for t<1/2 and negative for t>1/2.",
        interpretation="Printed formula remains distinct: eta^N(2M)_N/(2M)^N*(1-2^(1-N)) assumes uniform polarization and binomial conditional split. This report uses direct occupancy counts and does not use conditional-state probabilities.",
        limitations="Bias is a diagnostic under independent identically distributed photons and uniform pulse choice; it does not establish author settings. Original paper gives no polarization-bias scan. No training or result selection.",
    ), rows


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--output", required=True)
    o = Path(a.parse_args().output)
    data, rows = run()
    o.parent.mkdir(parents=True, exist_ok=True)
    o.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    with o.with_name("comparison.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("wrote", o, "and", o.with_name("comparison.csv"))


if __name__ == "__main__":
    main()
