"""Certified dense coding bounds; Python 3.9 standard library only."""
import argparse
import csv
import json
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from pathlib import Path

SCALE, TERMS, STEPS = 10**60, 70, 90


def add(a, b):
    return a[0]+b[0], a[1]+b[1]


def mul(a, c):
    return tuple(sorted((a[0]*c, a[1]*c)))


def sub(a, b):
    return a[0]-b[1], a[1]-b[0]


def series(x):
    """Outward fixed-point 2 atanh(z), including geometric remainder."""
    z = (x-1)/(x+1)
    lo = z.numerator*SCALE//z.denominator
    hi = -(-z.numerator*SCALE//z.denominator)
    z2 = z*z
    a = b = 0
    for k in range(TERMS):
        a += lo//(2*k+1)
        b += -(-hi//(2*k+1))
        lo = lo*z2.numerator//z2.denominator
        hi = -(-hi*z2.numerator//z2.denominator)
    tail = Q(2*hi, SCALE*(2*TERMS+1))/(1-z2)
    return Q(2*a, SCALE), Q(2*b, SCALE)+tail


LN2 = series(Q(2))


def log_bounds(x):
    x, k = Q(x), 0
    if x <= 0:
        raise ValueError("log domain")
    while x >= 2:
        x /= 2
        k += 1
    while x < 1:
        x *= 2
        k -= 1
    return add(series(x), mul(LN2, k))


LN10 = log_bounds(10)


def gap(n):
    n = Q(n)
    if n == 0:
        return Q(0), Q(0)
    return sub(sub(log_bounds(1+n+n*n), mul(log_bounds(1+n), 1+n)),
               mul(log_bounds(n), -n))


def coordinate(n, key):
    if key == "n":
        return n, n
    r = mul(log_bounds(1+2*n), Q(1, 2))
    if key == "r":
        return r
    return 20*r[0]/LN10[1], 20*r[1]/LN10[0]


def bisect(function, target, lo=Q(1), hi=Q(3)):
    assert function(lo)[1] < target < function(hi)[0]
    for _ in range(STEPS):
        mid = (lo+hi)/2
        a, b = function(mid)
        if b < target:
            lo = mid
        elif a > target:
            hi = mid
        else:
            raise ArithmeticError("increase interval precision")
    return lo, hi


def text(x):
    with localcontext() as ctx:
        ctx.prec = 42
        return str(Decimal(x.numerator)/Decimal(x.denominator))


def interval(a):
    # Exact rationals, rather than displayed decimal strings, define the bounds.
    return dict(lower=text(a[0]), upper=text(a[1]), exact=[str(x) for x in a])


TARGETS = {
    "thermal": [("n", "1.884", ".0005"), ("r", ".7809", ".00005"),
                ("dB", "6.78", ".005")],
    "squeezed": [("n", "1", ".5"), ("r", ".5493", ".00005"),
                 ("dB", "4.77", ".005")]}


def evaluate():
    root = bisect(gap, Q(0))
    rows, boxes = [], {}
    for name, targets in TARGETS.items():
        ns = root if name == "thermal" else (Q(1), Q(1))
        constraints = []
        for key, printed, half in targets:
            p, h = Q(printed), Q(half)
            actual = coordinate(ns[0], key)[0], coordinate(ns[1], key)[1]
            # The original squeezed n=1 equality is stricter than a rounding box.
            tolerance = Q("1e-9") if (name, key) == ("squeezed", "n") else h
            rows.append(dict(baseline=name, quantity=key, paper=printed, half_unit=half,
                             tolerance=text(tolerance),
                             actual_lower=text(actual[0]), actual_upper=text(actual[1]),
                             delta_lower=text(actual[0]-p), delta_upper=text(actual[1]-p),
                             passed=p-tolerance <= actual[0] and actual[1] <= p+tolerance))
            if name == "thermal":
                if key == "n":
                    lower, upper = (p-h, p-h), (p+h, p+h)
                else:
                    f = lambda n: coordinate(n, key)
                    lower, upper = bisect(f, p-h), bisect(f, p+h)
                constraints.append((key, lower, upper))
        if constraints:
            lower = max(constraints, key=lambda c: c[1][0])
            upper = min(constraints, key=lambda c: c[2][1])
            low, high = lower[1], upper[2]
            assert low[1] < high[0] and root[1] < low[0]
            # Certify the active constraints despite enclosing each inverse in a bracket.
            assert all(left == low or left[1] < low[0] for _, left, _ in constraints)
            assert all(right == high or high[1] < right[0] for _, _, right in constraints)
            boxes = {
                "constraints_in_n": {k: dict(lower_endpoint=interval(l),
                                             upper_endpoint=interval(u))
                                     for k, l, u in constraints},
                "feasible_n_lower_endpoint": interval(low),
                "feasible_n_upper_endpoint": interval(high),
                "active_lower": lower[0], "active_upper": upper[0],
                "true_root_intersects": root[1] >= low[0] and root[0] <= high[1],
                "distance_from_root": interval((low[0]-root[1], low[1]-root[0])),
                "capacity_residual_infimum": interval((gap(low[0])[0], gap(low[1])[1])),
                "capacity_residual_supremum": interval((gap(high[0])[0], gap(high[1])[1]))}
            for key in ("r", "dB"):
                boxes["feasible_"+key+"_lower_endpoint"] = interval(
                    (coordinate(low[0], key)[0], coordinate(low[1], key)[1]))
                boxes["feasible_"+key+"_upper_endpoint"] = interval(
                    (coordinate(high[0], key)[0], coordinate(high[1], key)[1]))
    squeezed_box = {}
    for key, p, h in TARGETS["squeezed"]:
        p, h = Q(p), Q(h)
        f = lambda n: coordinate(n, key)
        ends = ((p-h, p-h), (p+h, p+h)) if key == "n" else (
            bisect(f, p-h, Q(1, 2)), bisect(f, p+h, Q(1, 2)))
        squeezed_box[key] = dict(lower_endpoint=interval(ends[0]),
                                 upper_endpoint=interval(ends[1]))
    return dict(
        source="10.1103/PhysRevA.61.042302, Eqs. 10,12,14-17",
        unit="nat/use",
        method=dict(fixed_point_digits=60, atanh_terms=TERMS, root_steps=STEPS,
                    root_width_limit=str(Q(2, 2**STEPS)),
                    tail="2*z^(2m+1)/((2m+1)*(1-z^2)); 0<=z<=1/3"),
        thermal_root=interval(root),
        root_endpoint_gaps=[interval(gap(x)) for x in root],
        rounding_rows=rows, simultaneous_rounding=boxes,
        squeezed_rounding_constraints_in_n=squeezed_box,
        ordering=dict(coherent="D>C for n>0; no positive root",
                      squeezed="D<S on (0,1); D=S at 1; D>S on (1,infinity)",
                      thermal="D<T on (0,a); D=T at a; D>T on (a,infinity); unique a>0",
                      second_derivative_numerator=[-1, -2, 2, 3, 1],
                      polynomial_at_1_and_2=[3, -17]),
        scope="Supplementary diagnostic; original reproduction status unchanged"), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    path = parser.parse_args().output
    metrics, rows = evaluate()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
