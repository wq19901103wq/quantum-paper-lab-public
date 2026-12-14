#!/usr/bin/env python3
"""Continuous interval exclusion with rational arithmetic; standard library."""

import argparse
import csv
import json
import math
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path
import zhang_loss as old


class I:
    def __init__(self, a, b=None):
        self.a, self.b = F(a), F(a if b is None else b)
        if self.a > self.b:
            raise ValueError("reversed interval")

    def __add__(self, o):
        o = box(o)
        return I(self.a + o.a, self.b + o.b)

    __radd__ = __add__

    def __neg__(self):
        return I(-self.b, -self.a)

    def __sub__(self, o):
        return self + -box(o)

    def __rsub__(self, o):
        return box(o) + -self

    def __mul__(self, o):
        o = box(o)
        v = [a * b for a in (self.a, self.b) for b in (o.a, o.b)]
        return I(min(v), max(v))

    __rmul__ = __mul__

    def __truediv__(self, o):
        o = box(o)
        if o.a <= 0 <= o.b:
            raise ValueError("division across zero")
        return self * I(1 / o.b, 1 / o.a)

    def sqrt(self):
        if self.a < 0:
            raise ValueError("negative radicand")
        n = 10**18
        low = math.isqrt(self.a.numerator * n * n // self.a.denominator)
        high = math.isqrt(self.b.numerator * n * n // self.b.denominator) + 1
        return I(F(low, n), F(high, n))

    def square(self):
        if self.a >= 0:
            return I(self.a * self.a, self.b * self.b)
        if self.b <= 0:
            return (-self).square()
        return I(0, max(self.a * self.a, self.b * self.b))

    def values(self):
        return [float(self.a), float(self.b)]


def box(x):
    return x if isinstance(x, I) else I(x)


def db(x):
    # Decimal transcendental functions are correctly rounded. Enclose ln(10),
    # then each product and exponential before exact rational conversion.
    with localcontext() as ctx:
        ctx.prec = 60
        ln = Decimal(10).ln()
        f = F(x) / 10
        z = Decimal(f.numerator) / Decimal(f.denominator)
        v = [
            a * b
            for a in (z.next_minus(), z.next_plus())
            for b in (ln.next_minus(), ln.next_plus())
        ]
        return I(F(min(v).next_minus().exp().next_minus()), F(max(v).next_plus().exp().next_plus()))


T = I("0.1")
C = I(".988") * I(".990").square() * I(".943")


def inputs():
    data = old.load()
    gains = [(p, g) for p, g in data[8, "gain"] if g < 140 - 1e-8]
    rows = []
    for (p, s), (pa, a) in zip(data[10, "squeezed"], data[10, "anti"]):
        if p != pa:
            raise ValueError("unpaired powers")
        if gains[0][0] <= p <= gains[-1][0]:
            g = old.interp(gains, p)
            gi = I(F(g) - F(old.tolerance(8)), F(g) + F(old.tolerance(8)))
            x = 1 - I(1) / gi.sqrt()
            tol = F(old.tolerance(10))
            u = I((1 - db(F(s) + tol)).a, (1 - db(F(s) - tol)).b)
            v = I((db(F(a) - tol) - 1).a, (db(F(a) + tol) - 1).b)
            # Exact monotone endpoints for eta=uv/(v-u).
            eta = I(u.a * v.b / (v.b - u.a), u.b * v.a / (v.a - u.b))
            e = (C * T / eta * x).square() / (4 * I(p) * I(".001"))
            rows.append(dict(power_mw=p, gain=g, squeezed_db=s, anti_db=a, x=x, u=u, v=v, e=e))
    return rows


def b_bounds(row, e, x):
    k = (4 * e * row["power_mw"] * I(".001")).sqrt()
    amplitude = 4 * C * T * x.square() / k
    s = amplitude / row["u"] - (1 + x).square()
    a = amplitude / row["v"] - (1 - x).square()
    return max(F(0), s.a, a.a), min(s.b, a.b)


def solve(rows, budget=200000):
    lo, hi = max(r["e"].a for r in rows), min(r["e"].b for r in rows)
    initial = [float(lo), float(hi)]
    if lo > hi:
        return dict(status="empty", initial_e=initial, visited=0, pending=0)
    stack = [(I(lo, hi), [r["x"] for r in rows])]
    visited = rejected = 0
    gap = None
    while stack and visited < budget:
        e, xs = stack.pop()
        visited += 1
        bounds = [b_bounds(r, e, x) for r, x in zip(rows, xs)]
        lower, upper = max(b[0] for b in bounds), min(b[1] for b in bounds)
        if lower > upper:
            rejected += 1
            gap = lower - upper if gap is None else min(gap, lower - upper)
            continue
        scales = [hi - lo] + [r["x"].b - r["x"].a for r in rows]
        qs = [e] + xs
        widths = [(q.b - q.a) / s if s else F(0) for q, s in zip(qs, scales)]
        j = max(range(len(widths)), key=widths.__getitem__)
        q = qs[j]
        mid = (q.a + q.b) / 2
        if widths[j] == 0:
            stack.append((e, xs))
            break
        for part in (I(mid, q.b), I(q.a, mid)):
            child = list(xs)
            if j:
                child[j - 1] = part
            stack.append((part if j == 0 else e, child))
    return dict(
        status="empty" if not stack else "unresolved",
        initial_e=initial,
        visited=visited,
        rejected_leaves=rejected,
        pending=len(stack),
        budget=budget,
        minimum_exclusion_gap_b2=float(gap) if gap is not None else None,
        method="rational interval binary subdivision; sqrt enclosure 1e-18",
    )


def run(budget=200000):
    rows = inputs()
    return dict(
        source="quant-ph/0207076v1; equations 15-16; figures 8 and 10",
        csv_sha256=old.DIGEST,
        paper_reproduced=False,
        training_steps=0,
        original_judgment="unchanged; original E=.019/.021 conditions fail",
        assumptions="fixed archived float coordinates and interpolation; no interpolation error model",
        tolerances=dict(gain=old.tolerance(8), noise_db=old.tolerance(10)),
        continuous=solve(rows, budget),
        points=[{k: (v.values() if isinstance(v, I) else v) for k, v in r.items()} for r in rows],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    metrics = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        keys = ["power_mw", "gain", "squeezed_db", "anti_db", "e_lower", "e_upper"]
        w = csv.DictWriter(f, keys, lineterminator="\n")
        w.writeheader()
        for r in metrics["points"]:
            w.writerow({**{k: r[k] for k in keys[:4]}, "e_lower": r["e"][0], "e_upper": r["e"][1]})
    print(json.dumps(metrics["continuous"]))


if __name__ == "__main__":
    main()
