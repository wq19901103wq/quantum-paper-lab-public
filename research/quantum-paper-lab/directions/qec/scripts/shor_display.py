"""Recover Table II grids using outer bounds and exact decimal ties."""
from fractions import Fraction as F

import shor_grid_conflict as grids
import shor_smolin as model
import shor_tail as bounds

# Already published conflicting subset for the half-up model, not a blind split.
SEVEN = (4, 5, 6, 9, 10, 11, 14)
UNIT = 10**6


def feasible(data):
    """Closed relaxation in x=10^6(f−.81). Return all candidate (h,phase) cells.

    Use the first and last root as anchors. Let A be the first selected
    point. Each other selected point is A+j*h, with the last at j=N.
    Eliminate A by comparing every lower bound against every upper bound.
    Using closed intervals even at odd last digits can only add candidates.
    """
    err = grids.EPS
    ks = sorted(data, key=lambda k: data[k][1])
    a, b = ks[0], ks[-1]
    p0, pn = data[a][0], data[b][0]
    hmin = max(p-50-x-err for p, x in data.values())
    if hmin <= 0 or pn <= p0:
        raise ValueError("no finite segment-count bound")
    order = [a, b] + sorted(ks[1:-1], key=lambda k: data[k][1]-data[k][0])

    def visit(todo, low, high, lower, upper):
        if not todo:
            left = max(v-i*low for v, i in lower)
            right = min(v-i*low for v, i in upper)
            yield low, high, left, right
            return
        k, *rest = todo
        p, x = data[k]
        indices = [0] if k == a else [n] if k == b else range(n+1)
        for j in indices:
            if abs(p0+(pn-p0)*F(j, n)-p) > 100:
                continue
            # x < A+j*h <= x+h, and |A+j*h-p| <= 50, allowing root error.
            lows = lower + [(max(p-50, x-err), j)]
            highs = upper + [(p+50, j), (x+err, j-1)]
            lo, hi = low, high
            for v, i in lows:
                for w, m in highs:
                    # v-i*h <= A <= w-m*h
                    if i == m and v > w:
                        lo = hi+1
                    elif i > m:
                        lo = max(lo, (v-w)/(i-m))
                    elif i < m:
                        hi = min(hi, (v-w)/(i-m))
                if lo > hi:
                    break
            if lo <= hi:
                yield from visit(rest, lo, hi, lows, highs)

    for n in range(1, 1+int((pn-p0+100)//hmin)):
        yield from visit(order, hmin, (pn-p0+100)/n, [], [])


def recover(data):
    points = set()
    unresolved = 0
    for lo, hi, left, right in feasible(data):
        if lo != hi or left != right:
            unresolved += 1
            continue
        h, phase = lo, left % lo
        points.add((h, phase))
    valid = []
    for h, phase in sorted(points):
        if any(grids.next_point(x-grids.EPS, h, phase) !=
               grids.next_point(x+grids.EPS, h, phase) for _, x in data.values()):
            raise ArithmeticError("refine the root intervals")
        if all(round(grids.next_point(x, h, phase)/100)*100 == p for p, x in data.values()):
            valid.append((h, phase))
    return dict(closed_points=sorted(points), even_candidates=valid,
                unresolved_regions=unresolved)


def first_positive(k, h, phase):
    """Scan in increasing fidelity. Integer units are millionths of f."""
    start = 809500 + (810000+phase-809500) % h
    for n in range(start, 815001, h):
        if model.yield_rate(k, n/UNIT) > 0:
            if n == start:
                raise ValueError("range too short")
            return n
    raise ValueError("missing crossing")


def display(n):
    """Round exact integer millionths to four decimal places, ties to even."""
    return round(F(n, 100))


def analyze():
    data = grids.read()
    for k, (_, x) in data.items():
        bounds._strict_crossing(k, grids.BASE+x/UNIT, grids.EPS/UNIT)
    seven = recover({k: data[k] for k in SEVEN})
    full = recover(data)
    if seven["unresolved_regions"] or full["unresolved_regions"]:
        raise ValueError("grid not isolated")
    (params,) = seven["even_candidates"]
    if full["even_candidates"] != [params] or any(p.denominator != 1 for p in params):
        raise ValueError("inconsistent or nonintegral grid")
    h, phase = map(int, params)
    rows = []
    for k, paper in model.TABLE_II:
        n = first_positive(k, h, phase)
        before, after = F(n-h, UNIT), F(n, UNIT)
        if not (bounds._sign_interval(k, before)[0] > 0 and bounds._sign_interval(k, after)[1] < 0):
            raise ArithmeticError("uncertified crossing")
        target = round(paper*10000)
        rows.append(dict(k=k, in_seven=k in SEVEN, paper=f"{paper:.4f}",
                         previous=f"{float(before):.6f}", first=f"{float(after):.6f}",
                         previous_rate=model.yield_rate(k, float(before)),
                         first_rate=model.yield_rate(k, float(after)),
                         raw_delta=(n-100*target)/UNIT, tie=n % 100 == 50,
                         shown=f"{display(n)/10000:.4f}", delta=(display(n)-target)/10000,
                         half_up=(n+50)//100 == target, half_down=(n+49)//100 == target,
                         binary_format=f"{n/UNIT:.4f}" == f"{paper:.4f}",
                         shift_minus=display(first_positive(k, h, phase-1)) == target,
                         shift_plus=display(first_positive(k, h, phase+1)) == target))
    omitted = {}
    for skip in data:
        sub = recover({k: v for k, v in data.items() if k != skip})
        omitted[skip] = ("unique" if sub["even_candidates"] == [params]
                         and not sub["unresolved_regions"] else "undetermined")
    return rows, dict(units="1e-6 relative to 0.81", step=h, phase=phase,
                      seven=SEVEN, seven_search=seven, full_search=full,
                      leave_one_out=omitted,
                      matched=sum(r["delta"] == 0 for r in rows),
                      other_seven=sum(not r["in_seven"] and r["delta"] == 0 for r in rows),
                      sensitivity={key: sum(r[key] for r in rows) for key in
                                   ("half_up", "half_down", "binary_format", "shift_minus", "shift_plus")})
