"""Ten-round units audit; standard library only, outward interval coverage."""
import argparse
import csv
import json
import math
from decimal import Decimal as D, localcontext
from pathlib import Path
from dejmps_stopping import trajectory, REFERENCE

LOW, HIGH = 900, 1100
TOL = 1e-11


class I:
    """Binary64 interval with outward rounding after every basic operation."""
    def __init__(self, lo, hi=None):
        self.lo, self.hi = lo, lo if hi is None else hi

    def __add__(self, other):
        other = other if isinstance(other, I) else I(other)
        return I(math.nextafter(self.lo+other.lo, -math.inf),
                 math.nextafter(self.hi+other.hi, math.inf))

    __radd__ = __add__

    def __mul__(self, other):
        other = other if isinstance(other, I) else I(other)
        products = [a*b for a in (self.lo, self.hi)
                    for b in (other.lo, other.hi)]
        return I(math.nextafter(min(products), -math.inf),
                 math.nextafter(max(products), math.inf))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = other if isinstance(other, I) else I(other)
        if other.lo <= 0:
            raise ArithmeticError("nonpositive divisor enclosure")
        return self * I(math.nextafter(1/other.hi, -math.inf),
                        math.nextafter(1/other.lo, math.inf))


class Dual:
    """Interval automatic derivative with respect to the initial fidelity."""
    def __init__(self, value, derivative=0):
        self.value = value if isinstance(value, I) else I(value)
        self.derivative = derivative if isinstance(derivative, I) else I(derivative)

    def __add__(self, other):
        other = other if isinstance(other, Dual) else Dual(other)
        return Dual(self.value+other.value, self.derivative+other.derivative)

    __radd__ = __add__

    def __mul__(self, other):
        other = other if isinstance(other, Dual) else Dual(other)
        return Dual(self.value*other.value,
                    self.derivative*other.value+self.value*other.derivative)

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = other if isinstance(other, Dual) else Dual(other)
        return Dual(self.value/other.value,
                    (self.derivative*other.value+
                     -1*self.value*other.derivative)/(other.value*other.value))


def enclosure(lo, hi, derivative=False):
    a = I(lo, hi)
    # Subtraction is exact here by Sterbenz, except at 1 where it is also exact.
    b = I(1-hi, 1-lo)/3
    if derivative:
        a, b = Dual(a, 1), Dual(b, I(-1)/3)
    c = d = b
    u, v = a, b
    yd = yb = Dual(1) if derivative else I(1)
    sd = sb = Dual(1) if derivative else I(1)

    def scale(value):
        box = value.value if derivative else value
        middle = (box.lo+box.hi)/2
        if not math.isfinite(middle) or middle <= 0:
            raise ArithmeticError("rescale requires a finite positive midpoint")
        # An exact power of two, held constant during differentiation.
        return math.ldexp(1.0, math.frexp(middle)[1]-1)

    for _ in range(10):
        aa, bb, cc, dd = a*a+b*b, 2*c*d, c*c+d*d, 2*a*b
        n = aa+bb+cc+dd
        yd = yd*n/(sd*sd)/2
        k = scale(n)
        a, b, c, d = aa/k, bb/k, cc/k, dd/k
        sd = n/k
        good, bad = u*u+v*v, 2*u*v+4*v*v
        p = good+bad
        yb = yb*p/(sb*sb)/2
        k = scale(p)
        u, v = good/k, bad/k/3
        sb = p/k
    return 1024*yd/yb


def point(a, precision=60):
    with localcontext() as ctx:
        ctx.prec = precision
        a = D(str(a))
        ed, _, yd = list(trajectory(a, True, 10))[-1]
        eb, _, yb = list(trajectory(a, False, 10))[-1]
        return dict(initial=float(a), deutsch_yield=float(yd),
                    bennett_yield=float(yb), ratio=float(yd/yb),
                    apparent=float(1024*yd/yb),
                    deutsch_fidelity=float(1-ed), bennett_fidelity=float(1-eb))


def cover():
    """Partition whole domain; return every unresolved boundary enclosure."""
    stack = [(0.5, 1.0)]
    pending = []
    counts = dict(inside=0, outside=0, boundary=0, visited=0)
    while stack:
        lo, hi = stack.pop()
        counts["visited"] += 1
        if counts["visited"] > 2000000:
            raise ArithmeticError("coverage budget exhausted")
        try:
            value = enclosure(lo, hi)
            outside = value.hi < LOW or value.lo > HIGH
            inside = value.lo >= LOW and value.hi <= HIGH
        except ArithmeticError:
            outside = inside = False
        if outside or inside:
            counts["inside" if inside else "outside"] += 1
        elif hi-lo <= TOL:
            pending.append((lo, hi))
            counts["boundary"] += 1
        else:
            mid = (lo+hi)/2
            stack.extend(((mid, hi), (lo, mid)))
    groups = []
    for lo, hi in sorted(pending):
        if groups and lo == groups[-1][1]:
            groups[-1][1] = hi
        else:
            groups.append([lo, hi])
    return groups, counts


def root(lo, hi, target):
    with localcontext() as ctx:
        ctx.prec = 70
        lo, hi, target = D(str(lo)), D(str(hi)), D(target)
        def f(x):
            yd = list(trajectory(x, True, 10))[-1][2]
            yb = list(trajectory(x, False, 10))[-1][2]
            return 1024*yd/yb-target
        left = f(lo)
        if left*f(hi) >= 0:
            raise ArithmeticError("boundary group does not bracket a crossing")
        while hi-lo > D("1e-14"):
            mid = (lo+hi)/2
            if left*f(mid) > 0:
                lo = mid
            else:
                hi = mid
        return dict(target=int(target), bracket=[str(lo), str(hi)],
                    initial=float((lo+hi)/2))


def run(output):
    groups, counts = cover()
    roots = []
    for lo, hi in groups:
        values = [point(lo)["apparent"], point(hi)["apparent"]]
        targets = [t for t in (LOW, HIGH) if min(values) < t < max(values)]
        if len(targets) != 1:
            raise ArithmeticError("ambiguous boundary group")
        left, right = enclosure(lo, lo), enclosure(hi, hi)
        target = targets[0]
        if not ((left.hi < target < right.lo) or
                (right.hi < target < left.lo)):
            raise ArithmeticError("endpoint signs not enclosed")
        slope = enclosure(lo, hi, derivative=True).derivative
        if slope.lo <= 0 <= slope.hi:
            raise ArithmeticError("boundary derivative does not establish uniqueness")
        item = root(lo, hi, targets[0])
        item["derivative_enclosure"] = [slope.lo, slope.hi]
        roots.append(item)
    edges = [0.5]+[r["initial"] for r in roots]+[1.0]
    intervals = [[lo, hi] for lo, hi in zip(edges, edges[1:])
                 if LOW <= point((lo+hi)/2)["apparent"] <= HIGH]
    starts = sorted(set([0.5, 0.500001, 0.501, 0.505, 0.51, 0.525]
                        + [i/20 for i in range(10, 21)]
                        + [r["initial"] for r in roots]))
    rows = [point(a) for a in starts]
    with REFERENCE.open() as stream:
        archived = list(csv.DictReader(stream))
    differences = [abs(point(r["initial"])[key]-float(r[col]))
                   for r in archived for key, col in
                   (("deutsch_yield", "fraction"), ("bennett_yield", "bennett_fraction"),
                    ("ratio", "ratio"), ("deutsch_fidelity", "fidelity"),
                    ("bennett_fidelity", "bennett_fidelity"))]
    if max(differences) > 1e-12:
        raise ArithmeticError("archive mismatch")
    # Compare unrounded Decimal ratios, not serialized binary64 numbers.
    gaps = []
    for a in starts:
        ratios = []
        for precision in (50, 90):
            with localcontext() as ctx:
                ctx.prec = precision
                x = D(str(a))
                ratios.append(list(trajectory(x, True, 10))[-1][2] /
                              list(trajectory(x, False, 10))[-1][2])
        gaps.append(abs(ratios[0]-ratios[1]))
    if max(gaps) > D("1e-40"):
        raise ArithmeticError("precision mismatch")
    metrics = dict(rounds=10, window=[LOW, HIGH], apparent_factor=1024,
                   intervals=intervals, roots=roots, boundary_groups=groups,
                   coverage=counts, archive_max_abs_difference=max(differences),
                   precision_max_abs_difference=str(max(gaps)), rows=rows,
                   paper_reproduced=False,
                   limitation="Mixed-unit apparent ratios are not physical gains. Complete coverage and local derivative signs certify all crossings conditional on outward binary64 arithmetic.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
