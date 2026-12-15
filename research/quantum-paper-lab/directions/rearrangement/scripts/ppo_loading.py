#!/usr/bin/env python3
"""Finite-population shortest legal moves; stdlib only, no sampling."""
import argparse
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("reachable_rate", "all_mean", "all_std", "succ_mean", "succ_std")


def choose(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0


def order(h, c, k):
    """(last position, probability, mean sum, variance sum), positions 1..h."""
    if k == 0:
        yield 0, 1., 0., 0.
        return
    den = choose(h, c)
    for x in range(k, h + 1):
        w = choose(x - 1, k - 1) * choose(h - x, c - k) / den
        if w:
            yield x, w, x * (k + 1) / 2, (k - 1) * x * (x - k) / 12


@lru_cache(None)
def half(n, c):
    h, m = n // 2, n // 5
    base = m * (m - 1) / 2
    # B, short, lender triples are unnormalised mass, first and second moments.
    out = {s: [0., 0., 0.] for s in ("b", "s", "l")}
    out["v"], out["u"] = {}, {}

    def moments(name, z, k, shift):
        if c - z < k:
            return
        for _, w, a, var in order(h - 1, c - z, k):
            w *= (c / h if z else 1 - c / h)
            a += shift
            for i, val in enumerate((1, a, a*a + var)):
                out[name][i] += w * val

    for z in (0, 1):
        if not 0 <= c - z <= h - 1:
            continue
        if c >= m:
            moments("b", z, m - z, -base)
        if c == m - 1 and z == 0:
            moments("s", z, m - 1, -base)
        if c >= m + 1:
            moments("l", z, m + 1 - z, 1 - base)
        weight = c / h if z else 1 - c / h
        if c >= m and z == 0:
            for x, w, a, _ in order(h - 1, c, m):
                out["v"][x] = (weight*w, weight*w*(a-base))
        if c >= m + 1:
            k = m + 1 - z
            for y, w, _, _ in order(h - 1, c-z, k):
                u = y + 1
                p, b = out["u"].get(u, (0., 0.))
                out["u"][u] = (p+weight*w,
                                      b+weight*w*((k-1)*y/2-base))
    # Prefix moments over U: mass, U mass, U² mass, B mass, U B mass.
    pref, acc = [], [0.] * 5
    for u in range(h + 2):
        p, b = out["u"].get(u, (0., 0.))
        acc = [a+d for a, d in zip(acc, (p, u*p, u*u*p, b, u*b))]
        pref.append(tuple(acc))
    out["prefix"] = pref
    return out


def correction(a, b):
    """E[M], E[M²], E[(B_left+B_right)M] for V_a > U_b."""
    e = e2 = cross = 0.
    for v, (p, bs) in a["v"].items():
        w, uw, u2w, bw, ubw = b["prefix"][v-1]
        d = v*w - uw
        e += p*d
        e2 += p*(v*v*w - 2*v*uw + u2w)
        cross += bs*d + p*(v*bw-ubw)
    return e, e2, cross


def pair(a, b):
    pa, ea, qa = a["b"]
    pb, eb, qb = b["b"]
    r, e, q = pa*pb, ea*pb+eb*pa, qa*pb+qb*pa+2*ea*eb
    for x, y in ((a, b), (b, a)):
        d, d2, bd = correction(x, y)
        e -= d
        q += d2 - 2*bd
        ps, es, qs = x["s"]
        pl, el, ql = y["l"]
        r += ps*pl
        e += es*pl+el*ps
        q += qs*pl+ql*ps+2*es*el
    return r, e, q


def finish(r, e, q):
    return dict(zip(KEYS, (r, e, math.sqrt(max(0., q-e*e)),
                          e/r, math.sqrt(max(0., q/r-(e/r)**2)))))


def statistics(n, fixed=True):
    if n < 10 or n % 10:
        raise ValueError("N must be a positive multiple of 10, >=10")
    h, k = n//2, 3*n//5
    bins = [choose(h, c)*.6**c*.4**(h-c) for c in range(h+1)]
    terms = []
    for left in range(h+1):
        rights = (k-left,) if fixed else range(h+1)
        for right in rights:
            if not 0 <= right <= h:
                continue
            w = (choose(h, left)*choose(h, right)/choose(n, k)
                 if fixed else bins[left]*bins[right])
            terms.append(tuple(w*x for x in pair(half(n, left), half(n, right))))
    return finish(*(math.fsum(t[i] for t in terms) for i in range(3)))


def build():
    config = json.loads((ROOT/"configs/ppo-paper-v1.json").read_text())
    rows = []
    for paper in config["table_3"]:
        n = paper["sites"]
        fixed, iid = statistics(n), statistics(n, False)
        row = dict(paper)
        for key in KEYS:
            row["fixed_"+key], row["iid_"+key] = fixed[key], iid[key]
            row["delta_fixed_iid_"+key] = fixed[key]-iid[key]
        for model, values in (("fixed", fixed), ("iid", iid)):
            for scope in ("all", "succ"):
                row[model+"_"+scope+"_mean_se1000"] = values[scope+"_std"]/math.sqrt(1000)
                for metric in ("mean", "std"):
                    for baseline in ("astar", "ppo"):
                        row["delta_"+model+"_"+scope+"_"+metric+"_"+baseline] = (
                            values[scope+"_"+metric]-paper[baseline+"_"+metric])
        rows.append(row)
    return dict(paper=config["paper"], paper_reproduced=False,
                method="finite order statistics, hypergeometric count mixture",
                std_ddof=0, samples=0, sizes=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    data = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n",
                           encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data["sizes"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["sizes"])
    for r in data["sizes"]:
        print(r["sites"], *(f'{r["fixed_"+k]:.6f}' for k in KEYS))


if __name__ == "__main__":
    main()
