#!/usr/bin/env python3
"""Exact Bernstein certificate for Lougovski Fig. 12, separable R=0.5."""

from fractions import Fraction as Q
from math import comb, lcm
from pathlib import Path
import argparse, csv, json


# Sparse rational polynomial: exponent tuple -> Fraction.
def clean(p):
    return {e: c for e, c in p.items() if c}


def add(a, b):
    z = dict(a)
    for e, c in b.items():
        z[e] = z.get(e, Q(0)) + c
    return clean(z)


def scale(a, c):
    return clean({e: v * c for e, v in a.items()})


def mul(a, b):
    z = {}
    for e, c in a.items():
        for f, d in b.items():
            g = tuple(x + y for x, y in zip(e, f))
            z[g] = z.get(g, Q(0)) + c * d
    return clean(z)


def power(a, n):
    r = {(0,) * len(next(iter(a))): Q(1)}
    while n:
        if n & 1:
            r = mul(r, a)
        n //= 2
        if n:
            a = mul(a, a)
    return r


def var(n, i):
    e = [0] * n
    e[i] = 1
    return {tuple(e): Q(1)}


def pplus(*ps):
    z = {}
    for p in ps:
        z = add(z, p)
    return z


def dot(a, b):
    return pplus(*(mul(x, y) for x, y in zip(a, b)))


def e2(v):
    return pplus(*(mul(v[i], v[j]) for i in range(4) for j in range(i + 1, 4)))


def e3(v):
    return pplus(
        *(
            mul(mul(v[i], v[j]), v[k])
            for i in range(4)
            for j in range(i + 1, 4)
            for k in range(j + 1, 4)
        )
    )


def homogeneous():
    x = [var(4, i) for i in range(4)]
    # v_i^2 are w_i*x_i^2, with w=(100,99,99,100)
    w = (100, 99, 99, 100)
    z = [scale(power(x[i], 2), w[i]) for i in range(4)]
    S = pplus(*z)
    # Square Mv exactly. The common sqrt(99) of the middle rows
    # contributes a factor 99; exchanging those two rows leaves L fixed.
    raw = [
        ([110, 99, 99, 90], Q(1, 400)),
        ([10, 9, -11, -10], Q(99, 400)),
        ([10, -11, 9, -10], Q(99, 400)),
        ([90, -99, -99, 110], Q(1, 400)),
    ]
    A = []
    for coeff, factor in raw:
        f = pplus(*(scale(x[i], Q(coeff[i])) for i in range(4)))
        A.append(scale(power(f, 2), factor))
    if pplus(*A) != S:
        raise ArithmeticError("nonorthogonal transfer")
    L = [Q(121, 400), Q(99, 400), Q(99, 400), Q(81, 400)]
    B = [add(A[i], scale(S, -L[i])) for i in range(4)]
    # U = 53331/10000 * [ e2(v^2) S + 781/10000 e3(v^2) ]
    U = scale(add(mul(e2(z), S), scale(e3(z), Q(781, 10000))), Q(53331, 10000))
    D = Q(6477, 10000)
    P = add(scale(U, D - sum(a * a for a in L)), scale(mul(dot(B, B), S), -1))
    BL = pplus(*(scale(B[i], L[i]) for i in range(4)))
    H = add(power(P, 2), scale(mul(power(BL, 2), mul(U, S)), -4))
    return P, H


def restrict(poly, fixed):
    # fixed coordinate equals one; retain remaining variables in ascending original axis order.
    axes = [i for i in range(4) if i != fixed]
    out = {}
    for e, c in poly.items():
        ne = tuple(e[i] for i in axes)
        out[ne] = out.get(ne, Q(0)) + c
    return clean(out)


def bernstein(poly, n, lo, hi):
    # Return integer-scaled Bernstein coefficients on [lo/t,hi/t]^3.
    den = lcm(*(x.denominator for x in lo + hi))
    b = [int(x * den) for x in lo]
    c = [int(x * den) for x in hi]
    # Clear the polynomial denominator once; the multiplier is positive.
    den_poly = lcm(*(q.denominator for q in poly.values()))
    coeff = {e: int(a * den_poly) for e, a in poly.items()}
    # homogeneous degree n in each variable conversion T as given; common positive denominator.
    # Each axis operation uses cached integer T[h,i].
    for axis in range(3):
        T = {}
        for h in range(n + 1):
            for i in range(n + 1):
                val = sum(
                    comb(i, k) * comb(n - i, h - k) * b[axis] ** (i - k) * c[axis] ** k
                    for k in range(max(0, h - (n - i)), min(i, h) + 1)
                )
                T[h, i] = val * den ** (n - i)
        out = {}
        for e, a in coeff.items():
            i = e[axis]
            for h in range(n + 1):
                q = T[h, i]
                if not q:
                    continue
                ee = list(e)
                ee[axis] = h
                ee = tuple(ee)
                out[ee] = out.get(ee, 0) + a * q
        coeff = clean(out)
    return coeff


def analytic(polyid, fixed, lo, hi):
    # Region certificate: 2500 sum_{i!=j} w_i h_i^2 <=81 w_j, with fixed coordinate j=1.
    w = (100, 99, 99, 100)
    axes = [i for i in range(4) if i != fixed]
    lhs = sum(Q(2500 * w[i]) * hi[k] ** 2 for k, i in enumerate(axes))
    return lhs <= Q(81 * w[fixed])


def certify(poly, label, n, maxdepth=24):
    stats = []
    unresolved = []
    for fixed in range(4):
        p = restrict(poly, fixed)
        leaves = [0, 0]
        deepest = 0
        boxes = 0

        def rec(lo, hi, depth, axis):
            nonlocal deepest, boxes
            deepest = max(deepest, depth)
            boxes += 1
            cfs = bernstein(p, n, lo, hi)
            if all(v >= 0 for v in cfs.values()):
                leaves[0] += 1
                return True
            if analytic(label, fixed, lo, hi):
                leaves[1] += 1
                return True
            if depth >= maxdepth:
                unresolved.append((label, fixed, lo, hi, depth))
                return False
            mid = (lo[axis] + hi[axis]) / 2
            lhi = list(hi)
            lhi[axis] = mid
            rlo = list(lo)
            rlo[axis] = mid
            nxt = (axis + 1) % 3
            left = rec(lo, tuple(lhi), depth + 1, nxt)
            right = rec(tuple(rlo), hi, depth + 1, nxt)
            return left and right

        ok = rec((Q(0),) * 3, (Q(1),) * 3, 0, 0)
        stats.append(
            dict(
                polynomial=label,
                fixed_axis=fixed,
                bernstein_leaves=leaves[0],
                analytic_leaves=leaves[1],
                max_depth=deepest,
                boxes=boxes,
                complete=ok,
            )
        )
    return stats, unresolved


def check_constants():
    """Rational bounds for the sector budget and localized states."""
    alpha, dmax, gamma = Q("0.00235456"), Q(".01321"), Q("5.3331")
    # Use a lower bound for p to bound K=(.9-p+alpha*p)/.1 above.
    p = Q(".89791182167922")
    assert 0 < 2 * p - Q(".9") and (2 * p - Q(".9")) ** 2 < Q(".8025")
    K = 10 * (Q(".9") - p + alpha * p)
    assert 16 * alpha < 6**3 * dmax**2
    assert 4 * alpha > gamma * K**2
    assert alpha * (1 - dmax) ** 2 > Q(".0781") ** 2 * Q(3, 8)
    # Lower bound bracket sqrt(D(1+s^2/3)) - L0 - s L1, 0<=s<=.3.
    D = Q(".6477")
    b = Q(".44")  # .44 * sqrt(5.3331) > 1.016
    assert D * Q("1.03") > (b + Q(".3025") + Q(".3") * Q(".2475")) ** 2
    assert b * b * gamma > Q("1.016") ** 2
    assert Q(".77") ** 2 + Q(".23") ** 2 < D
    for ell in [Q(".3025"), Q(".2475"), Q(".2025")]:
        gap = 0 if ell == Q(".3025") else Q(".0385")
        rho = Q(".18")
        remainder = Q("1.007") + gap / rho - (1 - Q(".7") * ell - Q(".3025")) * rho
        assert remainder > 0 and 4 * ell * (1 - ell) < remainder**2


def run(output):
    check_constants()
    path = (
        Path(__file__).resolve().parents[1] / "results/w-cohorts-20261216/metrics.json"
    )
    old = json.loads(path.read_text())["records"]
    (target,) = [r for r in old if r["R"] == 0.5]
    assert target["paper"] == 0.33196772 and target["status"] == "unknown"
    assert round(target["lower"], 10) == 0.3440887633
    assert round(target["upper"], 10) == 0.3524231766
    P, H = homogeneous()
    stats = []
    bad = []
    for label, poly, n in (("P", P, 6), ("H", H, 12)):
        s, u = certify(poly, label, n)
        stats.extend(s)
        bad.extend(u)
    if bad:
        raise ArithmeticError(f"incomplete coverage: {len(bad)} boxes")
    verdicts = {str(r["R"]): ("excluded" if r is target else r["status"]) for r in old}
    metrics = {
        "verdicts": verdicts,
        "vacuum_root": "larger",
        "scope": "Lougovski arXiv:0903.0851v1 Fig.12, R=0.5, q=0.1, fully separable states, output-stage eq.(30)",
        "arithmetic": "Fraction exact sparse power coefficients and exact integer/rational Bernstein transforms",
        "degree": {"P": 6, "H": 12},
        "certificate_complete": not bad,
        "unresolved_boxes": len(bad),
        "boxes": stats,
        "paper_digitized_delta": 0.33196772,
        "tolerance": 0.02,
        "band_upper": 0.35196772,
        "old_global_lower": 0.3440887633,
        "new_global_lower": 0.3523,
        "old_feasible_upper": target["upper"],
        "gap_width": target["upper"] - 0.3523,
        "lower_minus_band_upper": 0.3523 - 0.35196772,
        "status": "excluded" if not bad and 0.3523 > 0.35196772 else "unresolved",
        "method_limit": "certificate applies to specified output-loss network and arbitrary fully separable mixtures; excludes this digitized Fig.12 point only",
    }
    out = Path(output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "quantity",
                "paper_or_reference",
                "this_run",
                "difference",
                "interpretation",
            ]
        )
        for name, ref, val, meaning in [
            (
                "delta_center",
                0.33196772,
                0.3523,
                "new lower bound minus plotted center",
            ),
            ("band_upper", 0.35196772, 0.3523, "strict exclusion margin"),
            ("old_lower", 0.3440887633, 0.3523, "lower-bound improvement"),
            (
                "feasible_upper",
                target["upper"],
                target["upper"],
                "retained feasible witness; not recalculated here",
            ),
        ]:
            w.writerow([name, ref, val, val - ref, meaning])
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    print(json.dumps(run(a.output), indent=2))
