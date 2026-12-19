"""Kimble Fig. 4: test independent positive logarithmic axis scales."""
import argparse
import csv
import hashlib
import json
from math import exp, log
from pathlib import Path

from qnd_dashed import LINES, TOL, amplitude, exclude, paired, summary
from qnd_source import COUNTS, SOURCE

EPS_SHA = "c97de759dd67d80d5fb69ddd3074eb5c9f542397e746f78c07b0d0c0ccbcd680"
LO, HI = .088, .113
DX = .001*log(10)/(455.624-216.8252)
DY = .001*log(10)/(487.9536-363.9834)
MARGIN = log((1+TOL)/(1-TOL)) + 2*DY


def vertices(eps=None):
    if eps:
        data = eps.read_bytes()
        if hashlib.sha256(data).hexdigest() != EPS_SHA:
            raise ValueError("Expected the Fig4.eps distributed with gr-qc/0008026v2")
        lines = data.splitlines()
    rows = []
    with SOURCE.open() as stream:
        for row in csv.DictReader(stream):
            u, v = float(row["u"]), float(row["v"])
            i, name = int(row["eps_line"]), row["curve"]
            if eps and [float(z) for z in lines[i-1].split()[:2]] != [u, v]:
                raise ValueError(f"Source mismatch on line {i}")
            x = 10**(2*(u-216.8252)/(455.624-216.8252)-1)
            y = 10**(2*(v-363.9834)/(487.9536-363.9834)-1)
            a = amplitude(x, name, .1)
            rows.append(dict(line=i, curve=name, x=x, paper=y, printed=a, printed_delta=a-y,
                             printed_relative=a/y-1, gwinc_relative=a/float(row["gwinc"])-1))
    if {c: sum(r["curve"] == c for r in rows) for c in COUNTS} != COUNTS or len(rows) != sum(COUNTS.values()):
        raise ValueError("Unexpected Fig. 4 path lengths")
    return rows


def q(r):
    z = exp(2*r)
    return (z*(1+z)-2)/(z*(1+z)+2)


def slope(r, s):
    z = exp(2*r)
    return (1+z/(1+z))*(1+s*s)*q(r)/(s*s+q(r)**2)-1


def tails(points):
    def gap(i, j):
        return log(points[j]["x"]/points[i]["x"])

    def rise(i, j):
        return log(points[j]["paper"]/points[i]["paper"])

    def secant(i, j):
        h, v = gap(i, j), rise(i, j)
        if h <= 2*DX or v <= MARGIN:
            raise ValueError("Ordered, rising segment required")
        return [(v-MARGIN)/(h+2*DX), (v+MARGIN)/(h-2*DX)]

    # The unique minimum is bracketed by lines 4746 and 4766, even with rounding.
    if min(rise(4757, i) for i in (4746, 4766)) <= MARGIN or slope(.01, HI) <= 0:
        raise ValueError("Minimum not bracketed")
    a, b = secant(4766, 4768), secant(4768, 4780)
    c, d = secant(4770, 4780), secant(4780, 4861)

    # Small t. If q has passed s, q/(s^2+q^2) retains at least this
    # fraction of its peak. Before the peak the slope only increases.
    r_max = .01 + .1*(gap(4746, 4780)+2*DX)
    q_max = q(r_max)
    if not HI < q_max < 1:
        raise ValueError("Check peak interval")
    retained = 2*LO*q_max/(LO**2+q_max**2)
    peak_min = 1/(2*HI)
    lower = (retained*peak_min-1)/(peak_min-1)
    small = dict(secants=[a, b], r_max=r_max, q_max=q_max,
                 paper_upper=b[1]/a[0], theory_lower=lower,
                 excluded=lower > b[1]/a[0])

    # Large t. q >= s, so 1 <= (1+s^2)q/(s^2+q^2) <= 1/q.
    r_min = 10*(gap(4766, 4770)-2*DX)
    q_min = q(r_min)
    if q_min <= HI:
        raise ValueError("Check large-t tail")
    z = exp(2*r_min)
    upper = (2/q_min-1)/(z/(1+z))
    large = dict(secants=[c, d], r_min=r_min, q_min=q_min,
                 paper_lower=c[0]/d[1], theory_upper=upper,
                 excluded=upper < c[0]/d[1])
    return small, large


def run(output, eps=None):
    rows = vertices(eps)
    points = {r["line"]: r for r in rows if r["curve"] == "fixed"}
    pairs = [paired(rows, *names) for names in (("conv", "si"), ("vo", "sv"))]
    slack = exp(4*(3*DX+DY))
    bounds = [max(p["allowed"][0] for p in pairs)/slack,
              min(p["allowed"][1] for p in pairs)*slack]
    if not LO <= bounds[0] <= bounds[1] <= HI:
        raise ValueError("Reference curves outside proof interval")
    small, large = tails(points)
    middle = exclude([points[i] for i in LINES], (LO, HI), dx=DX, dy=DY)
    others = [r for r in rows if r["curve"] != "fixed"]
    result = dict(fixed=summary(list(points.values()), "printed"),
                  controls=summary(others, "printed"), tolerance=TOL,
                  max_gwinc_relative=max(abs(r["gwinc_relative"]) for r in rows),
                  pairs=pairs, allowed=bounds, tested=[LO, HI], small=small,
                  middle=middle, large=large, eps_sha256=EPS_SHA,
                  all_scales_excluded=all(p["excluded"] for p in (small, middle, large)),
                  paper_reproduced=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--eps", type=Path)
    args = cli.parse_args()
    run(args.output, args.eps)
