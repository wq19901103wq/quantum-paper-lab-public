#!/usr/bin/env python3
"""Zhang Fig 19 joint (q=0.988 xi^2, t=sqrt(alpha_v)) feasibility.

Each point's fidelity band is translated to quadratic lower/upper bounds on q
as functions of t.  The intersection over all fourteen square/triangle points
and the physical domain is empty; repelling pairs are proved globally
infeasible with exact Fraction interval arithmetic.  Baselines (the original
four reference comparisons and the measured circles) reuse zhang_joint
unchanged.  Python 3 standard library only.
"""

import argparse
import csv
import json
import math
from fractions import Fraction as F
from pathlib import Path

import zhang_joint as base
from zhang_teleport import Optics

TOL = base.TOL                 # 3*.24/176.62
C = base.C                     # c = .985^2
DIGEST = base.DIGEST
REFERENCE = base.REFERENCE

# Victor detection plane (default Optics): alpha_v varies, xi5=.975.
_A = Optics()
D0 = 2.0 / (_A.xi2 * _A.xi2 * _A.alpha_ax) + 2.0      # 1 + V(1,1)
BETA = math.sqrt(_A.reflectivity) * _A.xi4 * _A.xi5
A0 = _A.xi1
QMAX = 0.988                   # q = .988 xi^2 with xi<=1


def load_records():
    """Same fixed Fig.19 rows as zhang_joint; zero power is vacuum."""
    data = base.load()
    pairs = {}
    for name, labels in (("square", ("observed_s", "observed_a")),
                         ("triangle", ("squeezed", "anti"))):
        maps = [{round(x): base.linear(y) for x, y in data[10, label]}
                for label in labels]
        pairs[name] = {p: (maps[0][p], maps[1][p]) for p in maps[0]}
    return [(name, x, y, (1., 1.) if round(x) == 0 else pairs[name][round(x)])
            for name in ("square", "triangle") for x, y in data[19, name]]


def point(series, power, paper, pr):
    """Quadratic q-bounds for one point; N(t)=c0+c1*t+c2*t^2."""
    vs, va = pr
    L = 2.0 / (paper + TOL)
    U = 2.0 / (paper - TOL)
    c2 = C * BETA * BETA * (vs + va - 2.0) / 2.0
    c1 = C * A0 * BETA * (vs - va)
    c0 = C * A0 * A0 * (vs + va - 2.0) / 2.0

    if not L < U < D0 and (vs, va) != (1., 1.):
        raise ValueError('Expected both denominators negative')

    def quad(den):
        return dict(c2=c2 / den, c1=c1 / den, c0=c0 / den)

    return dict(series=series, power_mw=power, key="%s@%d" % (series, round(power)),
                paper=paper, squeezed=vs, anti=va, L=L, U=U,
                c2=c2, c1=c1, c0=c0, qphys=base.physical_lower(pr),
                qlo=quad(L - D0), qhi=quad(U - D0))


def n_at(p, t):
    return p["c0"] + p["c1"] * t + p["c2"] * t * t


def q_interval(p, t):
    """Feasible q interval at fixed t, or None when N(t)>=0 (empty)."""
    n = n_at(p, t)
    if n >= 0:
        return None
    return (n / (p["L"] - D0), n / (p["U"] - D0))


def alive_domain(points):
    """Largest t interval on which every point has a non-empty q interval."""
    lo, hi = 0.0, 1.0
    for p in points:
        disc = p["c1"] * p["c1"] - 4.0 * p["c0"] * p["c2"]
        r1 = (-p["c1"] - math.sqrt(disc)) / (2.0 * p["c2"])
        lo = max(lo, max(0.0, r1))
    return (lo, hi)


def full_gap(points, qpmax, t):
    lo, hi = 0.0, QMAX
    for p in points:
        iv = q_interval(p, t)
        if iv is None:
            return None
        lo = max(lo, iv[0])
        hi = min(hi, iv[1])
    return hi - max(lo, qpmax)


def full_set_supremum(points, qpmax):
    lo, hi = alive_domain(points)
    best, bt = -1e100, None
    for k in range(0, 200001):
        t = lo + (hi - lo) * k / 200000.0
        g = full_gap(points, qpmax, t)
        if g is not None and g > best:
            best, bt = g, t
    for edge in (lo, hi):
        g = full_gap(points, qpmax, edge)
        if g is not None and g > best:
            best, bt = g, edge
    return dict(t_lower_all_n_negative=lo, t_upper=hi,
                supremum_gap=best, at_t=bt)


def pair_gap(p1, p2, t):
    i1 = q_interval(p1, t)
    i2 = q_interval(p2, t)
    if i1 is None or i2 is None:
        return None
    lo = max(i1[0], i2[0], p1["qphys"], p2["qphys"])
    hi = min(i1[1], i2[1], QMAX)
    return hi - lo


def pair_maxgap(p1, p2, pts=40000):
    best, bt = -1e100, None
    for k in range(pts + 1):
        t = k / float(pts)
        g = pair_gap(p1, p2, t)
        if g is not None and g > best:
            best, bt = g, t
    return best, bt


def refine(p1, p2, t0, pts=40000, radius=2e-3):
    best, bt = -1e100, None
    for k in range(pts + 1):
        t = t0 - radius + 2.0 * radius * k / float(pts)
        t = max(0.0, min(1.0, t))
        g = pair_gap(p1, p2, t)
        if g is not None and g > best:
            best, bt = g, t
    return best, bt


def quad_range(c2, c1, c0, ta, tb):
    """Exact range of c2*t^2+c1*t+c0 over [ta,tb] using Fractions."""
    c2, c1, c0, ta, tb = map(F, (c2, c1, c0, ta, tb))
    vals = [c2 * ta * ta + c1 * ta + c0, c2 * tb * tb + c1 * tb + c0]
    if c2:
        tv = F(-c1, 2 * c2)
        if ta <= tv <= tb:
            vals.append(c2 * tv * tv + c1 * tv + c0)
    return (min(vals), max(vals))


def pair_prove(p1, p2, budget=100000):
    """Prove that no (q,t) in [0,.988]x[0,1] satisfies both points.

    A subinterval is discarded when (i) either N is non-negative throughout
    (that point has no feasible q there) or (ii) a conservative lower bound of
    max(q_lo) exceeds an upper bound of min(q_hi), so the two feasible q sets
    cannot touch.  All arithmetic is exact rational interval arithmetic.
    """
    qpmax = max(F(p1["qphys"]), F(p2["qphys"]))
    stack = [(F(0), F(1))]
    visited = inconclusive = 0
    while stack and visited < budget:
        ta, tb = stack.pop()
        visited += 1
        n1 = quad_range(p1["c2"], p1["c1"], p1["c0"], ta, tb)
        n2 = quad_range(p2["c2"], p2["c1"], p2["c0"], ta, tb)
        qlo1 = quad_range(p1["qlo"]["c2"], p1["qlo"]["c1"], p1["qlo"]["c0"], ta, tb)
        qhi1 = quad_range(p1["qhi"]["c2"], p1["qhi"]["c1"], p1["qhi"]["c0"], ta, tb)
        qlo2 = quad_range(p2["qlo"]["c2"], p2["qlo"]["c1"], p2["qlo"]["c0"], ta, tb)
        qhi2 = quad_range(p2["qhi"]["c2"], p2["qhi"]["c1"], p2["qhi"]["c0"], ta, tb)
        lb = max(qlo1[0], qlo2[0], qpmax)
        ub = min(qhi1[1], qhi2[1], F(QMAX))
        if lb > ub:
            continue
        if n1[0] >= 0 or n2[0] >= 0:
            continue
        if tb - ta < F(1, 10**14):
            inconclusive += 1
            continue
        mid = (ta + tb) / 2
        stack.append((ta, mid))
        stack.append((mid, tb))
    proved = (visited <= budget and inconclusive == 0 and not stack)
    return dict(proved=proved, visited=visited, inconclusive=inconclusive,
                pending=len(stack), budget=budget,
                method="exact Fraction interval arithmetic; quadratics bounded "
                       "by endpoints and vertex")


def analytic_bound(p1, p2):
    """max_t (min hi - max lo) <= max_t (hi_1 - lo_2) for this pair."""
    diff = [F(p1["qhi"][k]) - F(p2["qlo"][k]) for k in ("c2", "c1", "c0")]
    return float(quad_range(*diff, 0, 1)[1])


def report_pair(p1, p2, best, bt, proof):
    return dict(points=[p1["key"], p2["key"]], max_gap=best, at_t=bt,
                analytic_gap_upper=analytic_bound(p1, p2), proof=proof)


def calculate():
    jm, rows = base.calculate()
    pts = [point(n, x, y, pr) for n, x, y, pr in load_records() if round(x)]
    qpmax = max(p["qphys"] for p in pts)
    full = full_set_supremum(pts, qpmax)

    pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            best, bt = pair_maxgap(pts[i], pts[j])
            if best < 0:
                rbest, rbt = refine(pts[i], pts[j], bt)
                if rbest > best:
                    best, bt = rbest, rbt
                proof = pair_prove(pts[i], pts[j])
                if proof["proved"]:
                    pairs.append((report_pair(pts[i], pts[j], best, bt, proof), best, bt))
    pairs.sort(key=lambda r: r[1], reverse=True)  # closest to zero first
    proven = [r for r in pairs]
    closest = proven[0] if proven else None
    robust = max(proven, key=lambda r: -r[1]) if proven else None

    t1 = 1.0
    boundary = []
    for p in pts:
        iv = q_interval(p, t1)
        boundary.append(dict(key=p["key"], series=p["series"],
                             power_mw=p["power_mw"], paper=p["paper"],
                             L=p["L"], U=p["U"], qphys=p["qphys"],
                             q_lo=iv[0] if iv else None,
                             q_hi=iv[1] if iv else None))
    lo = max(r["q_lo"] for r in boundary if r["q_lo"] is not None)
    hi = min(r["q_hi"] for r in boundary if r["q_hi"] is not None)
    lo_point = [r["key"] for r in boundary if r["q_lo"] == lo]
    hi_point = [r["key"] for r in boundary if r["q_hi"] == hi]

    bound = min((p["analytic_gap_upper"] for p, _, _ in proven), default=None)
    if bound is None or not math.isclose(bound, full["supremum_gap"], abs_tol=1e-12):
        raise ValueError("No certified joint maximum gap, check interval budget and inputs")
    joint = dict(
        feasible=not bool(proven),
        domain=dict(q_expression="0.988*xi^2", q_min_required=qpmax,
                    q_max=QMAX, t_expression="sqrt(alpha_v)", t_min=0.0,
                    t_max=1.0, all_points_alive_t=full),
        parameterization=dict(c=C, a=A0, beta=BETA, D0=D0),
        full_set=dict(analytic_gap_upper=bound, supremum_gap=full["supremum_gap"],
                      at_t=full["at_t"],
                      binding_lower_q_lo=lo_point, binding_upper_q_hi=hi_point,
                      boundary_at_t1=dict(q_intersection_lo=lo,
                                          q_intersection_hi=hi,
                                          gap=hi - lo),
                      points=boundary),
        repelling_pairs=dict(proved_count=len(proven),
                             minimal=[closest[0]] if closest else [],
                             robust=[robust[0]] if robust else [],
                             all=[r[0] for r in proven]),
        recompute_originals=dict(performed=False,
                                 reason="no common (q,t) exists for all points"),
    )
    metrics = dict(
        source="https://arxiv.org/pdf/quant-ph/0207076v1",
        doi="10.1103/PhysRevA.67.033802",
        input_sha256=DIGEST, tolerance=TOL,
        reference_plane="Victor (default Optics; t=sqrt(alpha_v) varies)",
        baseline=jm["baseline"],
        joint=joint,
        points=[{k: v for k, v in p.items() if k != "qlo" and k != "qhi"}
                for p in pts],
        paper_reproduced=False,
        scope=("Fig.19 joint (q,t) feasibility over all 14 points; original "
               "4 reference comparisons and 6 measured circles kept; Fig.10 "
               "coordinates fixed; unity normalized gains"),
    )
    for p, jp in zip(pts, metrics["points"]):
        jp["qlo"] = p["qlo"]
        jp["qhi"] = p["qhi"]
    return metrics, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                      allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    jj = metrics["joint"]
    print(json.dumps({
        "baseline": metrics["baseline"],
        "joint_feasible": jj["feasible"],
        "full_set_supremum_gap": jj["full_set"]["supremum_gap"],
        "proved_repelling_pairs": jj["repelling_pairs"]["proved_count"],
        "minimal": jj["repelling_pairs"]["minimal"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
