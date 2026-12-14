"""Exact rational certificate after deterministic two/three support discovery."""
import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

REFERENCE = Path('results/qnd-optics-20261215/reference.csv')


def det(v):
    a,g,b = v
    return a*b-g*g


def inverse(v):
    a,g,b = v
    d = det(v)
    return b/d,-g/d,a/d


def quad(v,k):
    a,g,b = v
    return a*k*k-2*g*k+b


def root(value, power=4):
    lo,hi = F(0),F(1)
    while hi**power < value:
        hi *= 2
    for _ in range(80):
        mid = (lo+hi)/2
        if mid**power <= value:
            lo = mid
        else:
            hi = mid
    return lo,hi


def load_points(path=REFERENCE):
    with open(path,newline='') as stream:
        points = sorted((F(r['x']),F(r['paper'])) for r in csv.DictReader(stream)
                        if r['figure']=='4' and r['curve']=='fixed')
    if len(points)!=101 or any(x<=0 or y<=0 for x,y in points):
        raise ValueError('expected all 101 positive fixed points')
    return points


def solve(points):
    kr = []
    for x,y in points:
        k = 2/(x*x*(1+x*x))
        kr.append((k,2*k*(x*y)**2))
    n = len(kr)
    def distance(i,j):
        k,r = kr[i]
        h,s = kr[j]
        return (k-h)**2/(r*s)
    distances = {(i,j):float(distance(i,j)) for i,j in combinations(range(n),2)}
    pair = max(distances,key=distances.get)
    best,support = distances[pair]/4,pair
    for i,j,k in combinations(range(n),3):
        a,b,c = distances[i,j],distances[i,k],distances[j,k]
        raw = (c*(a+b-c),b*(a+c-b),a*(b+c-a))
        if min(raw)<=0:
            continue
        w,v,z = (t/sum(raw) for t in raw)
        value = a*w*v+b*w*z+c*v*z
        if value>best:
            best,support = value,(i,j,k)
    weights = (F(1,2),F(1,2))
    if len(support)==3:
        i,j,k = support
        a,b,c = distance(i,j),distance(i,k),distance(j,k)
        raw = (c*(a+b-c),b*(a+c-b),a*(b+c-a))
        weights = tuple(t/sum(raw) for t in raw)
    moment = tuple(sum(w*(kr[i][0]**2,-kr[i][0],F(1))[j]/kr[i][1]
                       for w,i in zip(weights,support)) for j in range(3))
    u = tuple(t/2 for t in inverse(moment))
    ratios = [quad(u,k)/r for k,r in kr]
    if min(weights)<0 or sum(weights)!=1 or u[0]<=0 or det(u)<=0 or max(ratios)>1:
        raise ArithmeticError('support fails exact global determinant certificate')
    # Exact rational upward square root gives det(V)>=1 without float rounding.
    _,scale = root(1/det(u),2)
    v = tuple(t*scale for t in u)
    lower = root(4*det(moment))[0]-1
    def feasible(e):
        return all((1-e)**2<=quad(v,k)/r<=(1+e)**2 for k,r in kr)
    lo,hi = F(0),F(1)
    for _ in range(80):
        mid = (lo+hi)/2
        if feasible(mid):
            hi = mid
        else:
            lo = mid
    if not feasible(hi) or det(v)<1 or hi<lower:
        raise ArithmeticError('physical minimax enclosure failed')
    rows = []
    for i,((x,y),(k,r)) in enumerate(zip(points,kr)):
        ratio = math.sqrt(float(quad(v,k)/r))
        model = float(y)*ratio
        rows.append(dict(index=i,x=float(x),K=float(k),paper=float(y),model=model,
                         delta=model-float(y),relative_deviation=ratio-1,
                         absolute_relative_deviation=abs(ratio-1),
                         pass_3pct=abs(ratio-1)<=0.03))
    metrics = dict(paper_reproduced=False,point_count=n,tolerance_amplitude=0.03,
                   lower_bound=float(lower),upper_bound=float(hi),bound_gap=float(hi-lower),
                   exact_bounds=[str(lower),str(hi)],
                   covariance=dict(a=float(v[0]),g=float(v[1]),b=float(v[2]),determinant=float(det(v))),
                   certificate=dict(support_indices=list(support),support_x=[float(points[i][0]) for i in support],
                                    weights=[str(t) for t in weights],moment=[str(t) for t in moment],
                                    normalized_covariance=[str(t) for t in u],physical_covariance=[str(t) for t in v],
                                    determinant_max=str(det(u)),max_normalized_quadratic=str(max(ratios)),
                                    minimum_amplitude_ratio=min(r['relative_deviation']+1 for r in rows),
                                    both_sides_checked_exactly=True),
                   passed_3pct=sum(r['pass_3pct'] for r in rows),
                   budget=dict(pairs=n*(n-1)//2,triples=n*(n-1)*(n-2)//6,bisection_steps=80,training=0),
                   selection='all archived 101 vertices; no fitting, no random sampling')
    return metrics,rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args = parser.parse_args(argv)
    metrics,rows = solve(load_points())
    metrics['source'] = dict(paper='gr-qc/0008026v2, Fig.4, Eq.(52)',reference=REFERENCE.as_posix(),
                            sha256=hashlib.sha256(REFERENCE.read_bytes()).hexdigest())
    output = Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(metrics,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    with open(output.parent/'comparison.csv','w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({k:metrics[k] for k in ('lower_bound','upper_bound','bound_gap','covariance','passed_3pct')}))


if __name__=='__main__':
    main()
