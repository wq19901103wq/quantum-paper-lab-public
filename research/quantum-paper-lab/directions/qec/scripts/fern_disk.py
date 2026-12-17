"""Continuous disk-cap certificate for Fern et al., VI.A.1."""
import argparse
import csv
import json
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from math import isqrt
from pathlib import Path

if __package__:
    from .fern_css import PAPER_URL, TOL_BC
    from .fern_interval import ROOT_LO, ROOT_HI, f, p
else:
    from fern_css import PAPER_URL, TOL_BC
    from fern_interval import ROOT_LO, ROOT_HI, f, p

S = 10**24
PRINT = Q(".927334")
LOW = Q(".92733387157")
HIGH = Q(".92733387159")
TOL = Q(str(TOL_BC))


def dec(x):
    with localcontext() as ctx:
        ctx.prec = 100
        return format(Decimal(x.numerator) / x.denominator, 'f')


def down(x):
    return Q(x*S // 1, S)


def up(x):
    return -down(-x)


def radius_floor(v):
    return Q(isqrt((1-v*v)*S*S // 1), S)


def g(v, u):
    return f(v) - Q(21, 4)*v**3*u**4


def advance(box, floor=Q(0)):
    u, l, r = box
    if not (0 <= u <= Q(".38") and ROOT_HI <= l <= r <= 1):
        raise ValueError("outside sign and monotonicity bounds")
    return (up(-g(u, r)), down(min(g(l, u), g(r, u))),
            up(f(r)-Q(21, 4)*l**3*floor**4))


def tail(box):
    u, l, r = box
    return (0 <= u <= Q(".01") and ROOT_HI < l <= r <= 1
            and f(l)-l > Q(21, 4)*u**4)


def trial(l, r, floor=Q(0), ceiling=Q(1)):
    box = min(ceiling, radius_floor(l)+Q(1, S)), l, r
    trace = [box]
    for level in range(3):
        box = advance(box, floor if level == 0 else Q(0))
        trace.append(box)
        if tail(box) or box[1] <= ROOT_HI:
            break
    return trace


def cover(l, r, floor=Q(0), ceiling=Q(1), depth=0):
    trace = trial(l, r, floor, ceiling)
    if tail(trace[-1]) or depth == 48:
        yield {"band": [dec(l), dec(r)], "depth": depth,
               "initial_u_min": dec(floor), "proved": tail(trace[-1]),
               "trace": [list(map(dec, box)) for box in trace]}
    else:
        mid = (l+r)/2
        yield from cover(l, mid, floor, ceiling, depth+1)
        yield from cover(mid, r, floor, ceiling, depth+1)


def witness():
    # Exact point on the inside of the circle. Stop once below the axis root.
    u, v = radius_floor(LOW), LOW
    if u*u+v*v > 1:
        raise ArithmeticError("witness outside disk")
    trace = []
    for _ in range(4):
        trace.append([dec(down(u)), dec(up(u)), dec(down(v)), dec(up(v))])
        if u <= Q(".1") and 0 < v < ROOT_LO:
            return trace
        u, v = abs(g(u, v)), g(v, u)
    raise ArithmeticError("lower witness unresolved")


def solve():
    if not (p(ROOT_LO) < 0 < p(ROOT_HI) and 3*ROOT_LO**4 > 1
            and TOL == Q("5e-7") and PRINT-TOL <= LOW < HIGH < PRINT):
        raise ArithmeticError("invalid axis or tolerance")
    coarse = trial(PRINT, Q(1))
    leaves = list(cover(PRINT, Q(1)))
    split = Q(".37")
    leaves.extend(cover(HIGH, PRINT, ceiling=split))
    leaves.extend(cover(HIGH, PRINT, floor=split))
    gaps = [row["band"] for row in leaves if not row["proved"]]
    return {"paper": PAPER_URL+"#page=10", "axis": list(map(dec, (ROOT_LO, ROOT_HI))),
            "threshold_bounds": [dec(LOW), dec(HIGH)] if not gaps else None,
            "whole_rectangle": [list(map(dec, box)) for box in coarse],
            "box_columns": ["u_max", "v_min", "v_max"], "leaves": leaves,
            "unresolved_bands": gaps, "witness_columns": ["u_min", "u_max", "v_min", "v_max"],
            "witness": witness(), "passed": not gaps}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    result = solve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["metric", "paper_value", "actual", "signed_difference", "tolerance", "passed"])
        for label, x in [("failure_lower_bound", LOW), ("sufficient_upper_bound", HIGH),
                         ("printed_cap", PRINT)]:
            writer.writerow([label, dec(PRINT), dec(x), dec(x-PRINT), dec(TOL), result["passed"]])
    if not result["passed"]:
        raise SystemExit("unresolved bands")


if __name__ == "__main__":
    main()
