#!/usr/bin/env python3
"""图19双支传播和共同参数连续区间；仅标准库。"""
import argparse
import csv
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path

from zhang_teleport import Optics, fidelity, linear, victor_variance

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "results/zhang-pump-20261214/vertices.csv"
DIGEST = "574b16c18784cfd0ef5325ece025e61a0d9f993134275256213a13a99800f3df"
TOL = 3 * .24 / 176.62
C = .985**2


def load():
    raw = REFERENCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("input digest mismatch")
    data = {}
    axes = {10: ((52.63, 343.75, 0, 120), (198.75, 11.13, -6, 14)),
            18: ((41.63, 368, 0, 80), (167.75, 11.13, 0, 5)),
            19: ((58.13, 368, 0, 60), (187.75, 11.13, .48, .72))}
    for row in csv.DictReader(raw.decode().splitlines()):
        fig = int(row["figure"])
        if fig not in axes:
            continue
        vals = []
        for key, axis in zip(("eps_x", "eps_y"), axes[fig]):
            a, b, lo, hi = axis
            vals.append(lo + (float(row[key])-a)*(hi-lo)/(b-a))
        data.setdefault((fig, row["name"]), []).append(tuple(vals))
    return {k: sorted(v) for k, v in data.items()}


def input_pair(pair, xi):
    return tuple(1 + C*(v-1)/(.988*xi*xi) for v in pair)


def physical_lower(pair):
    """Necessary and sufficient q lower bound for positive physical two-axis covariance."""
    s, a = pair
    ds, da = s-1, a-1
    bound = max(0., -C*ds, -C*da)
    if ds+da > 0:
        bound = max(bound, -C*ds*da/(ds+da))
    elif ds or da:
        raise ValueError("no physical deconvolution")
    return bound


def propagate(pair, xi, bob=False, alpha=None):
    optics = replace(Optics(), xi5=1., alpha_v=1.) if bob else Optics()
    if alpha is not None:
        optics = replace(optics, alpha_v=alpha)
    s, a = input_pair(pair, xi)
    # Both gains remain one at the chosen plane; Eq4 includes gain-dependent vacuum.
    return fidelity(*(victor_variance(s, a, optics, 1., axis) for axis in ("x", "p")))


def intersect(left, right):
    return [(max(a,c), min(b,d)) for a,b in left for c,d in right
            if max(a,c) <= min(b,d)]


def polynomial_band(a, b, c, lo, hi, domain):
    """All closed intervals where lo <= a*t²+b*t+c <= hi, without grid search."""
    start, end = domain
    cuts = [start, end]
    for target in (lo, hi):
        if abs(a) < 1e-15:
            roots = [] if abs(b) < 1e-15 else [(target-c)/b]
        else:
            disc = b*b-4*a*(c-target)
            roots = [] if disc < 0 else [(-b-math.sqrt(disc))/(2*a),
                                                       (-b+math.sqrt(disc))/(2*a)]
        cuts += [x for x in roots if start <= x <= end]
    cuts = sorted(set(cuts))
    def inside(x):
        return lo-1e-12 <= a*x*x+b*x+c <= hi+1e-12
    spans = [(x,y) for x,y in zip(cuts, cuts[1:]) if inside((x+y)/2)]
    spans += [(x,x) for x in cuts if inside(x) and not any(l <= x <= h for l,h in spans)]
    return sorted(spans)


def constraints(records, kind, bob=False, xi=.972):
    result = [(0., 1.)]
    details = []
    for name, power, paper, pair in records:
        # Equal x/p optics => D=1+V and F=2/D.
        lower, upper = 2/(paper+TOL), 2/(paper-TOL)
        if kind == "visibility":
            optics = replace(Optics(), xi5=1., alpha_v=1.) if bob else Optics()
            d0 = 1 + victor_variance(1., 1., optics)
            b = math.sqrt(optics.reflectivity)*optics.xi4*optics.xi5*math.sqrt(optics.alpha_v)
            a = optics.xi1
            k = C*((pair[0]-1)*(a+b)**2+(pair[1]-1)*(a-b)**2)/2
            qmin = physical_lower(pair)
            if k == 0:
                allowed = [(math.sqrt(qmin/.988),1.)] if lower <= d0 <= upper else []
            else:
                # D=d0+k/q: solve band on q after multiplying by positive q.
                allowed = [(max(qmin, 1e-15), .988)]
                for coefficient, rhs in ((lower-d0,k), (d0-upper,-k)):
                    # coefficient*q <= rhs
                    if coefficient > 0:
                        allowed = intersect(allowed, [(0., rhs/coefficient)])
                    elif coefficient < 0:
                        allowed = intersect(allowed, [(rhs/coefficient, .988)])
                    elif rhs < 0:
                        allowed = []
                allowed = [(math.sqrt(l/.988), math.sqrt(h/.988)) for l,h in allowed]
        else:
            s, a = input_pair(pair, xi)
            base = Optics()
            beta = math.sqrt(base.reflectivity)*base.xi4*base.xi5
            aa = base.xi1
            qa = beta*beta*((s+a)/2-1)
            qb = aa*beta*(s-a)
            qc = 2-aa*aa+2/(base.xi2**2*base.alpha_ax)+(s+a)*aa*aa/2
            allowed = polynomial_band(qa,qb,qc,lower,upper,(0.,1.))
            if physical_lower(pair) > .988*xi*xi+1e-12:
                allowed = []
            allowed = [(l*l,h*h) for l,h in allowed]
        result = intersect(result, allowed)
        details.append(dict(series=name, power_mw=power, paper=paper, allowed=allowed))
    return dict(parameter="xi" if kind == "visibility" else "alpha_v",
                bob=bob, fixed_xi=None if kind == "visibility" else xi,
                feasible=result, constraints=details,
                method="analytic inequality intersection; floating roots, tolerance 1e-12")


def calculate():
    data = load()
    pairs = {}
    for name, labels in {"square": ("observed_s","observed_a"),
                         "triangle": ("squeezed","anti")}.items():
        maps = [{round(x): linear(y) for x,y in data[10,label]} for label in labels]
        pairs[name] = {p: (maps[0][p],maps[1][p]) for p in maps[0]}
    records = [(name,x,y,(1.,1.) if round(x)==0 else pairs[name][round(x)])
               for name in ("square","triangle") for x,y in data[19,name]]
    rows = []
    for name,x,y,pair in records:
        for bob in (True,False):
            for xi in (.972,.990):
                value = propagate(pair,xi,bob)
                rows.append(dict(series=name,model=f"{'Bob' if bob else 'Victor'}-{xi:.3f}",
                                 power_mw=x,paper=y,calculated=value,delta=value-y,
                                 tolerance=TOL,passed=abs(value-y)<=TOL))
    measured = {round(x):linear(y) for x,y in data[18,"victor"]}
    for x,y in data[19,"circle"]:
        value = fidelity(measured[round(x)],measured[round(x)])
        rows.append(dict(series="circle",model="offline",power_mw=x,paper=y,
                         calculated=value,delta=value-y,tolerance=TOL,passed=abs(value-y)<=TOL))
    scans = [constraints(records,"visibility",bob) for bob in (True,False)]
    scans += [constraints(records,"efficiency",xi=xi) for xi in (.972,.990)]
    summaries = []
    for name,model in dict.fromkeys((r["series"],r["model"]) for r in rows):
        group = [r for r in rows if (r["series"],r["model"])==(name,model)]
        summaries.append(dict(series=name,model=model,passed=sum(r["passed"] for r in group),
                              total=len(group),max_abs_delta=max(abs(r["delta"]) for r in group)))
    return dict(source="https://arxiv.org/pdf/quant-ph/0207076v1",input_sha256=DIGEST,
                tolerance=TOL,baseline=summaries,continuous=scans,paper_reproduced=False,
                scope="Fig19 only; fixed Fig10 input coordinates; unity normalized gains; independent one-parameter scans"), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics,rows = calculate()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(metrics,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"baseline":metrics["baseline"],"feasible":[s["feasible"] for s in metrics["continuous"]]}))


if __name__ == "__main__":
    main()
