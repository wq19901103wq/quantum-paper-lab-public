#!/usr/bin/env python3
"""Exact shortest-move statistics for arXiv:2401.04893v1 Table 3 (1D rearrangement).

Model (shared with configs/ppo-paper-v1.json, scripts/paper_1d.py):
  * N sites; each site independently occupied with probability p=0.6.
  * Left half atoms move right (+1), right half atoms move left (-1). The two
    central sites can exchange (one step across the centre), but no atom passes
    beyond the opposite central site.
  * Goal: fill the central 40%, positions [3N/10, 7N/10).

This module computes EXACTLY (combinatorial counting, no sampling)
  * the reachable rate,
  * the mean and population std of the shortest legal move count, reported
    both success-conditionally and over all episodes with failures counted as 0.

Every half has distinct distances from its centre (each site is one distance
level), so the k-th nearest atom always has distance >= k-1.  Consequences used
below (and cross-checked against exhaustive BFS in --verify for N=10 and N=20):

  * balanced feasible  <=>  c >= m atoms in the half,
  * lender feasible    <=>  c >= m+1 atoms,
  * exactly-(m-1)-atom short side is feasible iff the centre site is empty.

Half quantities (m = N/5 targets per half, C = m(m-1)/2 = target-distance sum):
  B   = sum of the m nearest distances - C            (balanced cost)
  V   = 0 if the centre site is occupied else the m-th nearest distance
        (B - short-cost; the wasted atom when the half skips its centre target)
  U   = (m+1)-th nearest distance + 1, or infinity if c < m+1
        (extra cost when this half supplies the crossing target)

For two halves with cL,cR >= m the true minimum equals
  B_L + B_R - max(0, V_L - U_R, V_R - U_L)
(the best of the three target splits: balanced, left-short+right-lender, or
right-short+left-lender).  When exactly one half has c = m-1 (centre empty) and
the other has c >= m+1 the minimum is S_short + Lend.  All other configurations
are unreachable.  Only the per-half joint distribution of (V, U) is needed for
the correction term; it has a closed form in terms of binomial coefficients.

The combinatorial identities for the order statistics of non-centre distances
b_1 < ... < b_k of the N = H-1 non-centre sites are
  P(b_k = v)            = C(v-1, k-1) p^k q^(v-k)
  P(b_k=x, b_{k+1}=y)   = C(x-1, k-1) p^(k+1) q^(y-k-1)
  E[sum b_1..b_k | b_k=v]            = v(k+1)/2
  E[(sum b_1..b_k)^2 | b_k=v]        = v^2 + 2v E[w] + Var(w) + E[w]^2,
with w a uniformly random (k-1)-subset of {1..v-1},
E[w]=(k-1)v/2, Var(w)=(k-1)v(v-k)/12.

CLI:  python3 scripts/ppo_exact.py --output <dir>/metrics.json [--verify]
Writes metrics.json and a sibling comparison.csv.  Stdlib only; rerunnable;
no machine paths or timestamps.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
from collections import deque
from math import comb

PAPER_URL = "https://arxiv.org/html/2401.04893v1"
LOADING_PROBABILITY = 0.6

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "configs/ppo-paper-v1.json").read_text())
PAPER_TABLE_3 = [tuple(row[k] for k in ("sites", "ppo_mean", "ppo_std", "astar_mean", "astar_std"))
                 for row in CONFIG["table_3"]]


def plan_cost(initial):
    """Minimize over the three ways of filling the central pair, or return None."""
    h, m = len(initial) // 2, len(initial) // 5
    halves = [[i for i, v in enumerate(side) if v == '1']
              for side in (initial[:h][::-1], initial[h:])]
    costs = []
    for k in (m - 1, m, m + 1):
        counts = (k, 2*m-k)
        if any(len(d) < c or (c < m and d[0] == 0)
               for d, c in zip(halves, counts)):
            continue
        costs.append(sum(sum(d[:c]) for d, c in zip(halves, counts))
                     - m*(m-1) + int(k != m))
    return min(costs, default=None)


def archive():
    data = json.loads((ROOT / "results/ppo-comparison-20261027/metrics.json").read_text())
    if CONFIG['reported_protocol']['loading_probability'] != LOADING_PROBABILITY:
        raise ValueError("loading probability mismatch")
    baseline = {}
    for group in data['assignment_comparisons']:
        n = group["sites"]
        records = group["records"]
        if n in baseline or len(records) != CONFIG["reported_protocol"]["test_episodes_per_size"]:
            raise ValueError("unexpected test grid")
        for r in records:
            initial = r["initial"]
            if len(initial) != n or set(initial) - set("01"):
                raise ValueError("bad initial state")
            cost = plan_cost(initial)
            if (cost is not None) != r["success"] or (cost or 0) != r["valid_moves"]:
                raise ValueError(f"assignment mismatch at {n} sites, seed {r['seed']}")
        summary = group["summary"]
        all_moves = summary["moves_all_episodes"]
        good = summary["moves_successful_episodes"]
        baseline[n] = dict(success_fraction=summary["success_fraction"],
                           all_mean=all_moves["mean"], all_std=all_moves["std"],
                           succ_mean=good["mean"], succ_std=good["std"])
    return baseline


def half_distrib(n, p):
    """Closed-form per-half joint distribution of (V, U) for balanced halves.

    Returns (mass, bsum): dicts keyed by (V, U) with U=None meaning infinity.
    mass[k] = P(state k), bsum[k] = P(state k) * E[B | state k].
    Only balanced-feasible halves (c >= m) appear.
    """
    H = n // 2
    m = n // 5
    N = H - 1                      # non-centre distance levels per half
    C = m * (m - 1) // 2
    q = 1.0 - p
    mass = {}
    bsum = {}

    def add(key, mm, bs):
        mass[key] = mass.get(key, 0.0) + mm
        bsum[key] = bsum.get(key, 0.0) + bs

    # --- centre occupied (zeta=1), probability p ---
    # V is always 0.  U = b_m + 1 if c_nc >= m, else infinity (c_nc = m-1).
    # (V=0, U=inf): exactly m-1 non-centre atoms.
    base = comb(N, m - 1) * (p ** (m - 1)) * (q ** (N - m + 1))
    es = 0.0
    for v in range(m - 1, N + 1):
        pb = comb(v - 1, m - 2) * (p ** (m - 1)) * (q ** (N - m + 1))
        es += (v * m / 2.0) * pb          # E[sum b_1..b_{m-1} | b_{m-1}=v]
    add((0, None), p * base, p * (es - C * base))
    # (V=0, U=v+1): b_m = v, c_nc >= m.
    for v in range(m, N + 1):
        pb = comb(v - 1, m - 1) * (p ** m) * (q ** (v - m))
        add((0, v + 1), p * pb, p * ((m - 1) * v / 2.0 - C) * pb)

    # --- centre empty (zeta=0), probability q ---
    # V = b_m.  U = b_{m+1}+1 if c_nc >= m+1 else infinity (c_nc = m).
    # (V=v, U=inf): exactly m non-centre atoms, b_m = v.
    for v in range(m, N + 1):
        pc = comb(v - 1, m - 1) * (p ** m) * (q ** (N - m))
        add((v, None), q * pc, q * (v * (m + 1) / 2.0 - C) * pc)
    # (V=x, U=y+1): b_m=x, b_{m+1}=y, c_nc >= m+1.
    for x in range(m, N):
        for y in range(x + 1, N + 1):
            pb = comb(x - 1, m - 1) * (p ** (m + 1)) * (q ** (y - m - 1))
            add((x, y + 1), q * pb, q * (x * (m + 1) / 2.0 - C) * pb)
    return mass, bsum


def partA_correction(mass, bsum):
    """Expectations of M, M^2 and B*M over both-halves-balanced episodes.

    M = max(0, V_L - U_R, V_R - U_L) with U=infinity for states that cannot
    lend.  Returns (EM, EM2, EBM) where EBM = E[B_L * M * 1[both balanced]].
    """
    keys = list(mass.keys())
    s = len(keys)
    vals = [k[0] for k in keys]
    uvs = [k[1] if k[1] is not None else 1e9 for k in keys]
    wt = [mass[k] for k in keys]
    bs = [bsum[k] for k in keys]
    em = em2 = ebm = 0.0
    for i in range(s):
        vi = vals[i]
        ui = uvs[i]
        wi = wt[i]
        bi = bs[i]
        acc1 = acc2 = acc3 = 0.0
        for j in range(s):
            mm = max(0.0, vi - uvs[j], vals[j] - ui)
            wj = wt[j]
            acc1 += wj * mm
            acc2 += wj * mm * mm
            acc3 += wj * mm
        em += wi * acc1
        em2 += wi * acc2
        ebm += bi * acc3
    return em, em2, ebm


def balanced_moments(n, p):
    """Single-half balanced moments.

    Returns (Pb, EB, EB2) with Pb = P(c>=m), EB = E[B*1[balanced]],
    EB2 = E[B^2*1[balanced]].
    """
    H = n // 2
    m = n // 5
    N = H - 1
    C = m * (m - 1) // 2
    q = 1.0 - p

    def pbin(k):
        return comb(N, k) * (p ** k) * (q ** (N - k))

    pb = p * sum(pbin(k) for k in range(m - 1, N + 1))
    pb += q * sum(pbin(k) for k in range(m, N + 1))

    eb1 = eb2_1 = 0.0      # zeta=1: B = sum b_1..b_{m-1} - C
    k = m - 1
    for v in range(m - 1, N + 1):
        pv = comb(v - 1, m - 2) * (p ** (m - 1)) * (q ** (v - m + 1))
        e = (k - 1) * v / 2.0
        var = (k - 1) * v * (v - k) / 12.0
        esum = v * (k + 1) / 2.0
        es2 = v * v + 2 * v * e + var + e * e
        eb1 += pv * (esum - C)
        eb2_1 += pv * (es2 - 2 * C * esum + C * C)

    eb0 = eb2_0 = 0.0      # zeta=0: B = sum b_1..b_m - C
    k = m
    for v in range(m, N + 1):
        pv = comb(v - 1, m - 1) * (p ** m) * (q ** (v - m))
        e = (k - 1) * v / 2.0
        var = (k - 1) * v * (v - k) / 12.0
        esum = v * (k + 1) / 2.0
        es2 = v * v + 2 * v * e + var + e * e
        eb0 += pv * (esum - C)
        eb2_0 += pv * (es2 - 2 * C * esum + C * C)

    return pb, p * eb1 + q * eb0, p * eb2_1 + q * eb2_0


def short_moments(n, p):
    """Exactly-(m-1)-atom short side (centre empty, always feasible).

    Returns (Pc, ES, ES2): probability and E[S], E[S^2] for the short side with
    S = sum b_1..b_{m-1} - C.
    """
    H = n // 2
    m = n // 5
    N = H - 1
    C = m * (m - 1) // 2
    q = 1.0 - p
    base = comb(N, m - 1) * (p ** (m - 1)) * (q ** (N - m + 1))
    es = es2 = 0.0
    k = m - 1
    for v in range(m - 1, N + 1):
        pb = comb(v - 1, m - 2) * (p ** (m - 1)) * (q ** (N - m + 1))
        e = (k - 1) * v / 2.0
        var = (k - 1) * v * (v - k) / 12.0
        esum = v * (k + 1) / 2.0
        es2v = v * v + 2 * v * e + var + e * e
        es += esum * pb
        es2 += es2v * pb
    return q * base, q * (es - C * base), q * (es2 - 2 * C * es + C * C * base)


def lender_moments(n, p):
    """Lender side (c >= m+1): Lend = sum first m+1 distances - C + 1.

    Returns (Pl, EL, EL2).
    """
    H = n // 2
    m = n // 5
    N = H - 1
    C = m * (m - 1) // 2
    q = 1.0 - p

    def pbin(k):
        return comb(N, k) * (p ** k) * (q ** (N - k))

    pl = p * sum(pbin(k) for k in range(m, N + 1))
    pl += q * sum(pbin(k) for k in range(m + 1, N + 1))

    # zeta=1: Lend = sum b_1..b_m - C + 1, need c_nc >= m.
    es1 = es21 = 0.0
    k = m
    for v in range(m, N + 1):
        pv = comb(v - 1, m - 1) * (p ** m) * (q ** (v - m))
        e = (k - 1) * v / 2.0
        var = (k - 1) * v * (v - k) / 12.0
        esum = v * (k + 1) / 2.0
        es2v = v * v + 2 * v * e + var + e * e
        es1 += esum * pv
        es21 += es2v * pv
    pge = sum(pbin(k) for k in range(m, N + 1))
    t1 = es1 - C * pge + pge
    t2 = es21 + 2 * (1 - C) * es1 + (C - 1) * (C - 1) * pge

    # zeta=0: Lend = sum b_1..b_{m+1} - C + 1, need c_nc >= m+1.
    es0 = es20 = 0.0
    k = m + 1
    for v in range(m + 1, N + 1):
        pv = comb(v - 1, m) * (p ** (m + 1)) * (q ** (v - m - 1))
        e = (k - 1) * v / 2.0
        var = (k - 1) * v * (v - k) / 12.0
        esum = v * (k + 1) / 2.0
        es2v = v * v + 2 * v * e + var + e * e
        es0 += esum * pv
        es20 += es2v * pv
    pge2 = sum(pbin(k) for k in range(m + 1, N + 1))
    t3 = es0 - C * pge2 + pge2
    t4 = es20 + 2 * (1 - C) * es0 + (C - 1) * (C - 1) * pge2
    return pl, p * t1 + q * t3, p * t2 + q * t4


def exact_stats(n, p=LOADING_PROBABILITY):
    """Exact reachable rate and move mean/std for one Table-3 size.

    Returns a dict with 'reachable_rate', 'succ' and 'all' mean/std (population
    std, ddof=0) where 'all' counts unreachable episodes as 0 moves.
    """
    mass, bsum = half_distrib(n, p)
    em, em2, ebm = partA_correction(mass, bsum)
    pb, eb, eb2 = balanced_moments(n, p)
    pc, es, es2 = short_moments(n, p)
    pl_, el, el2 = lender_moments(n, p)

    # Part A: both halves balanced-feasible.
    ea = 2 * eb * pb - em
    ea2 = (2 * pb * eb2 + 2 * eb * eb) - 4 * ebm + em2
    # Part B: one side short (c=m-1, centre empty), the other lends (c>=m+1).
    ebr = 2 * (es * pl_ + pc * el)
    ebr2 = 2 * (es2 * pl_ + 2 * es * el + pc * el2)

    reachable = pb * pb + 2 * pc * pl_
    e1 = ea + ebr
    e2 = ea2 + ebr2

    if reachable <= 0:
        return dict(reachable_rate=0.0, succ_mean=0.0, succ_std=0.0,
                    all_mean=0.0, all_std=0.0)
    succ_mean = e1 / reachable
    succ_var = e2 / reachable - succ_mean * succ_mean
    all_var = e2 - e1 * e1
    return dict(
        reachable_rate=reachable,
        succ_mean=succ_mean,
        succ_std=math.sqrt(max(succ_var, 0.0)),
        all_mean=e1,
        all_std=math.sqrt(max(all_var, 0.0)),
    )


def brute_bfs(n):
    """Reverse multi-source BFS over all 2^N states; shortest move counts.

    Only for small N (exhaustive cross-check).  Returns dict state_bits -> cost.
    Correctly handles the two central targets (a left atom can move into H, a
    right atom into H-1): a predecessor of state with occupied site i is either
    i-1 (when i-1 is in the left half and empty) or i+1 (when i+1 is in the
    right half and empty).
    """
    h = n // 2
    lo, hi = 3 * n // 10, 7 * n // 10
    dest = [s + 1 if s < h else s - 1 for s in range(n)]
    fullmask = 0
    for t in range(lo, hi):
        fullmask |= 1 << t
    dist = {}
    q = deque()
    for st in range(1 << n):
        if (st & fullmask) == fullmask:
            dist[st] = 0
            q.append(st)
    while q:
        after = q.popleft()
        for s, d in enumerate(dest):
            if (after & (1 << s)) or not (after & (1 << d)):
                continue
            before = after ^ (1 << s) ^ (1 << d)
            if before not in dist:
                dist[before] = dist[after] + 1
                q.append(before)
    return dist


def verify():
    """Exhaustive BFS cross-check for N=10 and N=20. Returns list of reports."""
    reports = []
    for n in (10, 20):
        p = LOADING_PROBABILITY
        dist = brute_bfs(n)
        est = exact_stats(n, p)
        reach = 0.0
        e1 = 0.0
        e2 = 0.0
        for s in range(1 << n):
            if s in dist:
                c = bin(s).count("1")
                prob = (p ** c) * ((1 - p) ** (n - c))
                dd = dist[s]
                reach += prob
                e1 += prob * dd
                e2 += prob * dd * dd
        r = dict(
            n=n,
            reachable_rate=est["reachable_rate"],
            reachable_bfs=reach,
            all_mean=est["all_mean"],
            all_mean_bfs=e1,
            succ_mean=est["succ_mean"],
            succ_mean_bfs=e1 / reach if reach else 0.0,
        )
        r["status"] = "OK" if (abs(reach - est["reachable_rate"]) < 1e-9
                               and abs(e1 - est["all_mean"]) < 1e-6
                               and abs(e2 - est["all_std"] ** 2 - est["all_mean"] ** 2) < 1e-4) else "FAIL"
        reports.append(r)
    return reports


def build_series():
    """Compute exact statistics for all eight Table-3 sizes."""
    rows = []
    local = archive()
    for (sites, ppo_mean, ppo_std, astar_mean, astar_std) in PAPER_TABLE_3:
        loc = local[sites]
        ex = exact_stats(sites)
        rows.append(dict(
            sites=sites,
            paper_ppo_mean=ppo_mean, paper_ppo_std=ppo_std,
            paper_astar_mean=astar_mean, paper_astar_std=astar_std,
            local_success_fraction=loc["success_fraction"],
            local_all_mean=loc["all_mean"], local_all_std=loc["all_std"],
            local_succ_mean=loc["succ_mean"], local_succ_std=loc["succ_std"],
            exact_reachable_rate=ex["reachable_rate"],
            exact_succ_mean=ex["succ_mean"], exact_succ_std=ex["succ_std"],
            exact_all_mean=ex["all_mean"], exact_all_std=ex["all_std"],
            delta_ppo=ex["all_mean"] - ppo_mean,
            delta_astar=ex["all_mean"] - astar_mean,
            delta_local=ex["all_mean"] - loc["all_mean"],
        ))
    return rows


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True,
                    help="path to write metrics.json; comparison.csv is written "
                         "next to it")
    ap.add_argument("--verify", action="store_true",
                    help="run exhaustive BFS cross-check for N=10 and N=20")
    args = ap.parse_args(argv)

    out_path = os.path.abspath(args.output)
    out_dir = os.path.dirname(out_path)
    os.makedirs(out_dir, exist_ok=True)

    verification = verify() if args.verify else None
    series = build_series()
    if verification is not None:
        status = all(r["status"] == "OK" for r in verification)
    else:
        status = None

    payload = {
        "experiment": {
            "paper": PAPER_URL,
            "direction": "rearrangement",
            "scope": "Exact combinatorial counting of the shortest legal move count "
                     "for Table 3 sizes; compared against paper PPO/A* and the local "
                     "1000-episode SciPy assignment baseline.",
            "method": "per-half order-statistic DP with closed forms; correction "
                      "max(0, V_L-U_R, V_R-U_L) over balanced halves; short/lender "
                      "splits for exactly-one-short configurations; failures count "
                      "as 0 moves.",
            "verification": verification,
            "status": "passed" if status else ("incorrect" if status is False else "computed"),
        },
        "loading_probability": LOADING_PROBABILITY,
        "sizes": series,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    csv_path = os.path.join(out_dir, "comparison.csv")
    header = ["sites",
              "paper_ppo_mean", "paper_ppo_std", "paper_astar_mean", "paper_astar_std",
              "local_success_fraction", "local_all_mean", "local_all_std",
              "local_succ_mean", "local_succ_std",
              "exact_reachable_rate", "exact_succ_mean", "exact_succ_std",
              "exact_all_mean", "exact_all_std", "delta_ppo", "delta_astar", "delta_local"]
    with open(csv_path, "w", encoding="utf-8") as fh:
        fh.write(",".join(header) + "\n")
        for r in series:
            fh.write(",".join(
                "%.6f" % r[k] if isinstance(r[k], float) else str(r[k])
                for k in header) + "\n")

    print("wrote %s" % out_path)
    print("wrote %s" % csv_path)
    if verification is not None:
        for r in verification:
            print("verify N=%d status=%s" % (r["n"], r["status"]))
    return 0 if status is not False else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
