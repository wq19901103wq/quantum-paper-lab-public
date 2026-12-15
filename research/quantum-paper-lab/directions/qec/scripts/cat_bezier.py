"""Fixed adjacent-chord-limited Bezier hypothesis, DSS Fig. 8; stdlib only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from cat_capacity import BASE, ARCHIVE, read, polyline_distance
from cat_interpolation import distance, pchip, roots, evaluate
from cat_strokes import anchors, chordal, SAMPLING_SHA

RULES = ("continuous", "integer_linear", "integer_pchip", "chordal", "limited_bezier")


def controls(points):
    """Sixth-neighbour tangent, clipped separately to half each adjacent chord."""
    incoming, outgoing = [], []
    for i, point in enumerate(points):
        if i == 0:
            a = b = tuple((y-x)/3 for x, y in zip(point, points[1]))
        elif i == len(points)-1:
            a = b = tuple((y-x)/3 for x, y in zip(points[i-1], point))
        else:
            tangent = tuple((y-x)/6 for x, y in zip(points[i-1], points[i+1]))
            length = math.hypot(*tangent)
            def clip(edge):
                scale = min(1, edge/(2*length)) if length else 0
                return tuple(v*scale for v in tangent)
            a = clip(math.dist(points[i-1], point))
            b = clip(math.dist(point, points[i+1]))
        incoming.append(a)
        outgoing.append(b)
    return [(a, tuple(x+v for x,v in zip(a,u)),
             tuple(y-v for y,v in zip(b,w)), b)
            for a,b,u,w in zip(points,points[1:],outgoing,incoming[1:])]


def coefficients(control):
    return tuple((a, 3*(b-a), 3*(a-2*b+c), -a+3*b-3*c+d)
                 for a,b,c,d in zip(*control))


def nearest(point, curves, tol=1e-11):
    """Global segment search; all stationary roots plus segment endpoints."""
    best, selected = math.inf, None
    for index, cs in enumerate(curves):
        offsets = [(c[0]-v, *c[1:]) for c,v in zip(cs,point)]
        polynomial = [0.0]*6
        for c in offsets:
            for i,a in enumerate(c):
                for j in range(1,4):
                    polynomial[i+j-1] += a*j*c[j]
        for t in [0.0, 1.0]+roots(polynomial,tol):
            d = math.hypot(*(evaluate(c,t) for c in offsets))
            if d < best:
                best, selected = d, index
    return best, selected


def stats(rows, rule):
    worst = max(rows, key=lambda r:r[rule])
    return dict(count=len(rows), outside=sum(r[rule]>2 for r in rows),
                max_distance_ps=worst[rule],
                worst=dict(p=worst["p"], line=worst["line"],
                           xy=worst["xy"], nearest_segment=worst.get(rule+"_segment")))


def calculate():
    vertices = [r for r in csv.DictReader(read(BASE/"vertices.csv", ARCHIVE))
                if r["figure"] == "8"]
    previous = {(r["method"],float(r["x"]),float(r["y"])):float(r["curve_distance_ps"])
                for r in csv.DictReader(read(BASE/"sampling.csv", SAMPLING_SHA))}
    rows = []
    convergence = 0.0
    changed = 0
    for p in range(1,8):
        points = anchors(p)
        curves = [coefficients(c) for c in controls(points)]
        old_curves = chordal(points)
        smooth = pchip(points)
        first_y = anchors(p,False)[1][1]
        for v in vertices:
            if v["method"] != f"cat_{p}":
                continue
            xy = (float(v["x"]),float(v["y"]))
            fine, segment = nearest(xy,curves)
            coarse, _ = nearest(xy,curves,1e-9)
            convergence = max(convergence,abs(fine-coarse))
            changed += (fine<=2)!=(coarse<=2)
            pd, ps = distance(*xy,smooth)
            cd, cs = nearest(xy,old_curves)
            rows.append(dict(p=p, line=int(v["line"]), xy=xy,
                             first=xy[1]>=first_y,
                             continuous=previous[f"cat_{p}",*xy],
                             integer_linear=polyline_distance(*xy,points),
                             integer_pchip=pd, integer_pchip_segment=ps,
                             chordal=cd, chordal_segment=cs,
                             limited_bezier=fine, limited_bezier_segment=segment))
    if len(rows)!=1259 or sum(r["first"] for r in rows)!=209:
        raise ValueError("archived point population/grouping changed")
    def group(rs):
        return {rule:stats(rs,rule) for rule in RULES}
    summary = []
    for p in range(1,8):
        for rule in RULES:
            s = stats([r for r in rows if r["p"]==p],rule)
            summary.append(dict(p=p,method=rule,count=s["count"],
                                outside=s["outside"],max_distance_ps=s["max_distance_ps"]))
    inputs = [BASE/"vertices.csv", BASE/"sampling.csv",
              *[Path(__file__).with_name(n) for n in
                ("cat_bezier.py","cat_capacity.py","cat_strokes.py","cat_interpolation.py")]]
    result = dict(paper="quant-ph/9706061v3",figure=8,diagnostic_only=True,
                  tolerance_ps=2,training_steps=0,selection="one fixed hypothesis; no target fitting",
                  overall=group(rows),
                  by_style={s:group([r for r in rows if r["p"]%2==parity])
                            for s,parity in (("solid",1),("dashed",0))},
                  by_region={s:group([r for r in rows if r["first"]==value])
                             for s,value in (("first",True),("remaining",False))},
                  convergence=dict(root_tolerances=[1e-9,1e-11],
                                   max_distance_change_ps=convergence,classification_changes=changed),
                  explains_all=all(r["limited_bezier"]<=2 for r in rows),
                  inputs={str(p.relative_to(BASE.parents[1])):hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in inputs})
    if convergence>=1e-7 or changed:
        raise ArithmeticError("distance convergence criterion failed")
    return result,summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outdir",type=Path,required=True)
    args = parser.parse_args()
    result, summary = calculate()
    args.outdir.mkdir(parents=True,exist_ok=True)
    (args.outdir/"metrics.json").write_text(
        json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    with (args.outdir/"comparison.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(summary[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)


if __name__ == "__main__":
    main()
