"""Cirac et al. Fig. 2, s=kappa*t. No population data enter the drive."""
import argparse
import csv
import json
from bisect import bisect_right
from math import atan2, copysign, cos, exp, pi, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"
NAMES = ("P1", "P2", "Pa")
GRID = [i / 1000 for i in range(-10000, 10001)]


def pulse(s):
    if s >= 0:
        return 1.
    x = -sqrt(3)*s/2
    c, v = exp(s/2)*cos(x), exp(s/2)*sin(x)/sqrt(3)
    a, b = (c-v)/2, (c+v)/2  # alpha1, beta1 at -s
    return (2*b-a)/sqrt(1-a*a-2*b*b)


def interp(line, t):
    x, y = line
    j = bisect_right(x, t)
    if not j or j == len(x):
        return y[j-1 if j else 0]
    return y[j-1]+(y[j]-y[j-1])*(t-x[j-1])/(x[j]-x[j-1])


def drive(line, mode):
    def u(t):
        if t >= 0 or t < line[0][0]:
            return pulse(t)
        z = interp(line, t)
        if mode == "positive":
            return z
        return copysign(sqrt(z) if mode == "intensity" else z, pulse(t))
    return u


def propagate(u, window=40):
    a, d, b, e, loss = 1., 0., 0., 0., 0.
    states, defect = [], 0.
    for i in range(-1000*window, 1000*window):
        if abs(i) <= 10000:
            states.append((a, d, (e-b)/sqrt(2)))
        terms = []
        for offset, scale in ((0, 0), (.5, .0005), (.5, .0005), (1, .001)):
            t = (i+offset)/1000
            p, q = u(t), u(-t)
            A, D, B, E = (v+scale*k for v, k in zip((a,d,b,e), terms[-1] if terms else (0,)*4))
            terms.append((-p*B, -q*E, p*A-B, q*D-E-2*B, 2*(B+E)**2))
        a,d,b,e,loss = (v+(k+2*l+2*m+n)/6000
                        for v,(k,l,m,n) in zip((a,d,b,e,loss), zip(*terms)))
        defect = max(defect, abs(a*a+d*d+b*b+e*e+loss-1))
    mirror = max(max(abs(x-v), abs(y-u0), abs(z-w))
                 for (x,y,z),(u0,v,w) in zip(states, reversed(states)))
    return [[x*x for x in col] for col in zip(*states)], dict(
        alpha2=d, leakage=loss, conservation=defect, reversal=mirror)


def gap(line, t, y):
    x, values = line
    lo, hi = t-.03, t+.03
    ys = [interp(line, lo), interp(line, hi), *values[bisect_right(x,lo):bisect_right(x,hi)]]
    return max(0, min(ys)-y, y-max(ys))


def compare(ref, values, writer, mode, name):
    x, y = ref
    sim = (GRID, values)
    z = [interp(sim,t) for t in x]
    i, j = bisect_right(GRID,x[0]), bisect_right(GRID,x[-1])
    clipped = ([x[0], *GRID[i:j], x[-1]], [z[0], *values[i:j], z[-1]])
    errors = []
    for t,r,v in zip(x,y,z):
        writer.writerow((mode,name,t,r,v,v-r))
        errors.append(abs(v-r))
    f = max(gap(clipped,t,r) for t,r in zip(x,y))
    b = max(gap(ref,t,v) for t,v in zip(*clipped))
    return dict(mae=sum(errors)/len(x), maximum=max(errors), over01=sum(e>.01 for e in errors),
                forward=f, reverse=b, passed=max(f,b)<=.005)


def run(output):
    points = {key: [] for key in (*NAMES,"g1")}
    with (ROOT/"cirac-transfer-1997-20261213/comparison.csv").open() as file:
        for row in csv.DictReader(file):
            points[row["curve"]].append((float(row["kappa_t"]),float(row["figure"])))
    refs = {k: tuple(zip(*v)) for k,v in points.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    result = {}
    with output.with_name("comparison.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("mode","curve","kappa_t","figure","simulation","delta"))
        for mode in ("theory","field","intensity","positive"):
            u = pulse if mode=="theory" else drive(refs["g1"],mode)
            curves, stats = propagate(u)
            if mode=="theory":
                longer,_ = propagate(u,60)
                stats["window"] = max(abs(a-b) for c,d in zip(curves,longer) for a,b in zip(c,d))
                stats["ideal"] = max(abs(stats["alpha2"]-1),stats["window"],stats["leakage"],
                                     stats["conservation"],stats["reversal"]) <= 1e-8
            stats["center"] = [c[10000] for c in curves]
            stats["valley"] = min(curves[0][11000:11501])
            for key,c in zip(NAMES,curves):
                stats[key] = compare(refs[key],c,writer,mode,key)
            result[mode] = stats
        for label,fn in (("signed",float),("magnitude",abs),("power",lambda u:u*u)):
            result[label] = compare(refs["g1"],[fn(pulse(t)) for t in GRID],writer,label,"g1")
    zero = 2*pi/(3*sqrt(3))
    # Post hoc robustness: enclose the central plot rectangles, keep dark-mode sign.
    center_boxes = {}
    for key in ("P1", "Pa"):
        values = [v for t, v in points[key] if abs(t) <= .03]
        values.extend(interp(refs[key], t) for t in (-.03, .03))
        center_boxes[key] = [min(values)-.005, max(values)+.005]

    def crossing(p, r):
        return 2*atan2(sqrt(3*p), sqrt(2*r)-sqrt(p))/sqrt(3)
    low, high = crossing(.20,.52), crossing(.28,.48)
    x = refs["P1"][0]
    # Cover each possible zero, the nearest .001 sample, and the full
    # horizontal tolerance. Include both endpoints of the clipped polyline.
    left, right = low-.0305, high+.0305
    valley = [y for t, y in points["P1"] if left <= t <= right]
    valley.extend(interp(refs["P1"], t) for t in (left, right))
    result["robust"] = dict(low=low, high=high, center_boxes=center_boxes,
                            floor=min(valley), nearest_sample_bound=.0005**2/2)

    j = bisect_right(x,zero)
    result["sampling"] = dict(zero=zero, paper=interp(refs["P1"],zero),
                              width=x[j]-x[j-1], bound=(x[j]-x[j-1])**2/8+1/3522,
                              with_x_rounding=(x[j]-x[j-1]+2/267.9)**2/8+1/3522)
    with (ROOT/"cirac-loss-1997-20261214/comparison.csv").open() as file:
        rows = list(csv.DictReader(file))
    for gamma in sorted({r["gamma"] for r in rows}):
        group = [r for r in rows if r["gamma"]==gamma]
        diff = [float(r["probability"])-float(r["paper"]) for r in group]
        result["loss_"+gamma] = dict(points=len(group), passed=sum(abs(d)<=34.015762/16904 for d in diff),
                                     endpoint_delta=diff[-1])
    output.write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
