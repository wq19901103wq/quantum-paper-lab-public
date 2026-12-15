"""Matched Deutsch ten-round target, continuous near-critical inputs."""
import argparse
import csv
import json
from decimal import Decimal as D, localcontext
from pathlib import Path
from dejmps_units import I, Dual
from dejmps_stopping import trajectory

TOL = 1e-7
MAX_ROUNDS = 64


def evolution(e, half, one):
    """Track excess/initial excess, even at e=0; no cancelled subtraction."""
    a = half+e
    b = c = d = (half+-1*e)/3
    x, y = one, one
    for _ in range(10):
        p = (a+b)*(a+b)+(c+d)*(c+d)
        x, y = x*(1+-2*b)/p, y*p/2
        b, c, d = 2*c*d/p, (c*c+d*d)/p, 2*a*b/p
        a = half+e*x
    return x, y


def bennett(e, half, one):
    x, y = one, one
    for n in range(MAX_ROUNDS+1):
        yield n, x, y
        a = half+e*x
        r = (half+-1*e*x)/3
        p = (a+r)*(a+r)+4*r*r
        x, y = x*(1+-2*r)/p, y*p/2


def value(e, forced=None, precision=70):
    with localcontext() as ctx:
        ctx.prec = precision
        e = D(str(e))
        xd, yd = evolution(e, D("0.5"), D(1))
        for n, xb, yb in bennett(e, D("0.5"), D(1)):
            if (forced is None and xb >= xd) or n == forced:
                return dict(initial=str(D("0.5")+e), bennett_rounds=n,
                            target=str(D("0.5")+e*xd),
                            deutsch_yield=str(yd), bennett_yield=str(yb),
                            ratio=str(yd/yb), excess_deutsch=str(xd),
                            excess_bennett=str(xb))
        raise ArithmeticError("Bennett budget exhausted")


def odds(lo, hi, derivative=False):
    """Compare infidelity odds without subtracting two fidelities close to 1."""
    e = Dual(I(lo, hi), 1) if derivative else I(lo, hi)
    r = (.5 + -1*e)/(.5+e)
    b = c = d = r/3
    yd = xd = 1
    for _ in range(10):
        s = 1+b+c+d
        p = ((1+b)*(1+b)+(c+d)*(c+d))/(s*s)
        yd, xd = yd*p/2, xd*(1+-2*b/s)/p
        den = 1+b*b
        b,c,d = 2*c*d/den, (c*c+d*d)/den, 2*b/den
    return b+c+d, yd, xd, r


def history(r):
    """Bennett odds are increasing in the input odds on [0,1]."""
    y = x = I(1)
    for n in range(MAX_ROUNDS+1):
        yield n, r, y, x
        p = (9+6*r+5*r*r)/(9*(1+r)*(1+r))
        x = x*(1+-2*r/(3*(1+r)))/p
        y = y*p/2
        def step(u):
            return (6*u+4*u*u)/(9+u*u)
        r = I(step(I(r.lo)).lo,step(I(r.hi)).hi)


def classify(lo, hi):
    rd, yd, xd, r = odds(lo, hi)
    for n, rb, yb, xb in history(r):
        # At the separatrix only the excess test is informative.
        g = rd + -1*rb
        if g.hi < 0 or xd.lo > xb.hi:
            continue
        if g.lo >= 0 or xb.lo >= xd.hi:
            ratio = yd/yb
            if ratio.lo > 1100:
                return n, "above", [ratio.lo, ratio.hi]
        return None
    return None


def cover():
    stack = [(0.0, 0.05)]
    pending, leaves = [], []
    visited = 0
    while stack:
        lo, hi = stack.pop()
        visited += 1
        if visited > 50000:
            pending.extend([[lo, hi]]+[[a, b] for a, b in stack])
            break
        try:
            result = classify(lo, hi)
        except (ArithmeticError, OverflowError):
            result = None
        if result is not None:
            leaves.append((lo, hi, *result))
        elif hi-lo <= TOL:
            pending.append([lo, hi])
        else:
            mid = (lo+hi)/2
            stack.extend(((mid, hi), (lo, mid)))
    groups = []
    for lo, hi in sorted(pending):
        if groups and lo == groups[-1][1]:
            groups[-1][1] = hi
        else:
            groups.append([lo, hi])
    return leaves, groups, visited


def function(e, n, target=None):
    xd, yd = evolution(e, D("0.5"), D(1))
    for k, xb, yb in bennett(e, D("0.5"), D(1)):
        if k == n:
            return xb-xd if target is None else yd/yb-D(target)


def boundary(lo, hi):
    nl, nr = value(lo)["bennett_rounds"], value(hi)["bennett_rounds"]
    failed = dict(enclosure_offset=[lo,hi], resolved=False)
    if abs(nl-nr) != 1 or lo <= 0:
        return failed
    n = min(nl,nr)
    rd, yd, _, r = odds(lo, hi)
    # On the entire box, Bennett has not reached the target by n-1 and
    # has reached it by n+1. Its fidelity is monotone in round number.
    for k, rb, yb, _ in history(r):
        if k == n-1 and rb.lo <= rd.hi:
            return failed
        if k == n:
            lower = (yd/yb).lo  # stopping later can only decrease Bennett yield
        if k == n+1:
            if rb.hi >= rd.lo or lower <= 1100:
                return failed
            break

    def gap(l,h):
        target, _, _, rb = odds(l,h,True)
        for _ in range(n):
            u = rb.value
            den = 9+u*u
            deriv = (54+72*u+-6*u*u)/(den*den)
            rb = Dual((6*u+4*u*u)/den, deriv*rb.derivative)
        return target + -1*rb

    slope = gap(lo,hi).derivative
    left, right = gap(lo,lo).value, gap(hi,hi).value
    if not ((slope.hi < 0 and left.lo > 0 and right.hi < 0) or
            (slope.lo > 0 and left.hi < 0 and right.lo > 0)):
        return failed
    with localcontext() as ctx:
        ctx.prec = 70
        l, h = D.from_float(lo), D.from_float(hi)
        fl = function(l,n)
        while h-l > D("1e-24"):
            mid = (l+h)/2
            if fl*function(mid, n) > 0:
                l = mid
            else:
                h = mid
        return dict(bennett_rounds=n, ratio_lower=lower,
                    enclosure_offset=[lo,hi], derivative=[slope.lo,slope.hi], resolved=True,
                    initial=str(D("0.5")+(l+h)/2),
                    bracket_initial=[str(D("0.5")+l),str(D("0.5")+h)],
                    left_rounds=nl, right_rounds=nr)


def run(output):
    leaves, groups, visited = cover()
    certificates = [boundary(*group) for group in groups]
    roots = [c for c in certificates if c['resolved']]
    complete = visited <= 50000 and len(roots) == len(groups)
    bound = min([l[4][0] for l in leaves]+[c['ratio_lower'] for c in roots]) if complete else None
    edges = [D(0)]+[D(r["initial"])-D("0.5") for r in roots if "initial" in r]+[D("0.05")]
    rows = []
    for lo, hi in zip(edges, edges[1:]) if complete else []:
        row = value((lo+hi)/2)
        row.update(initial_lo=str(D("0.5")+lo), initial_hi=str(D("0.5")+hi))
        row["near_1000"] = 900 <= D(row["ratio"]) <= 1100
        row["representative_only"] = True
        rows.append(row)
    limit, endpoint = value(0), value("0.05")
    with localcontext() as ctx:
        ctx.prec = 70
        old = list(trajectory(D("0.55"), True, 10))[-1]
        bt = list(trajectory(D("0.55"), False, 64, old[0]))[-1]
        archive_gap = abs(D(endpoint["ratio"])-old[2]/bt[2])
    metrics = dict(model="Deutsch 10; Bennett first F >= Deutsch output, per-round Werner",
                   domain="0.5 < A <= 0.55", window=[900, 1100],
                   coverage=dict(visited=visited, classified=len(leaves),
                                 boundary_groups=len(groups),
                                 leaf_width=TOL, unresolved=sum(not r["resolved"] for r in certificates)),
                   coverage_budget_exhausted=visited > 50000,
                   unresolved_initial_intervals=[[0.5+lo, 0.5+hi] for lo, hi in (c["enclosure_offset"] for c in certificates if not c["resolved"])],
                   global_ratio_lower=bound,
                   unresolved=[r for r in certificates if not r["resolved"]],
                   boundaries=roots, segments=rows, right_limit=limit,
                   endpoint=endpoint, endpoint_old_ratio_difference=str(archive_gap),
                   classified_ratio_bounds=[min(x[4][0] for x in leaves),
                                            max(x[4][1] for x in leaves)],
                   paper_reproduced=False,
                   limitation="Conditional on outward binary64 interval arithmetic; numeric roots refined with Decimal. Author comparison rule unknown.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    with output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
