"""Offline pure-state refinements, Lougovski arXiv:0903.0851v1 eq30.

Fixed output loss, q=.1, tolerance=.02, no training or new digitisation.
Reuse W_OUTPUT_COMPARISON.md, W_LOSS_BOUNDS_COMPARISON.md and w_output.py.
Author code was not found in the archived search; see the W output comparison for sources.

Fully separable pure ket: z_i are excitation/vacuum ratios, s=sum|z_i|^2,
w_i=|z_i|^2/s. Then pr/q^2=e2(w)+s*e3(w)+s^2*e4(w)>=e2(w).
For Fig11's real normalized Hadamard matrix, expanding fourth powers gives
sum|Ha|^4 <= 1/4+e2(w)+6 sqrt(prod w), also for complex a by the triangle
inequality. AM-GM on complementary pair products gives 6 sqrt(prod w)<=e2.
Thus Delta>=3/4-3R/4 for pure products. Vacuum-zero cases follow by limits.
For mixtures use e2<=3/8, so Delta_j>=3/4-sqrt(3/2)*sqrt(e2_j).
Conditional weights alpha_j=lambda_j*q_j/q obey
E_alpha sqrt(e2_j)<=sum lambda_j sqrt(p_j*r_j)/q<=sqrt(pr)/q.
Concavity of Delta in the output probabilities then gives the distinct
mixed bound Delta>=3/4*(1-sqrt(R)). Fig12 is not Hadamard.

For a pure 1+3 block product the singleton single-excitation mass u obeys
u(1-u)<=3R/8. With v=(1-sqrt(1-1.5R))/2, u<=v or u>=1-v.
In output coordinates F_i=|y_i|^2, singleton amplitude has magnitude between
max(0,2 max b_i-sum b_i) and sum b_i, b_i=|M_ij|sqrt(F_i).
Use both necessary triangle constraints on every singleton j. A box covering
the output probability simplex is discarded only if both branches fail.
Collision purity is convex, hence its maximum over a box/simplex is at a
vertex. Branch the box with largest purity bound; stopping at any budget
retains an upper bound over ALL unsearched boxes, not a local optimum.
Binary64 with conservative guard, not a formal directed-rounding proof.
1+3 mixtures retain the archived separate bound; no new upper search.
"""
import argparse
import csv
import hashlib
import heapq
import importlib.util
import itertools
import json
import math
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('w_output_local', CONTROL/'scripts/w_output.py')
wo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wo)
GUARD = 1e-10


def simplex_box(lo, hi):
    lo, hi = list(lo), list(hi)
    for _ in range(3):
        if sum(lo)>1+GUARD or sum(hi)<1-GUARD:
            return None
        for i in range(4):
            lo[i] = max(lo[i],1-sum(hi[j] for j in range(4) if j!=i)-GUARD)
            hi[i] = min(hi[i],1-sum(lo[j] for j in range(4) if j!=i)+GUARD)
            if lo[i]>hi[i]+GUARD:
                return None
    return lo,hi


def purity_cap(lo,hi):
    """Three coordinates at endpoints; fourth determined by sum F=1."""
    best = 0.0
    for free in range(4):
        others = [i for i in range(4) if i!=free]
        for bits in itertools.product((0,1),repeat=3):
            f = [0.0]*4
            for i,b in zip(others,bits):
                f[i] = (lo,hi)[b][i]
            f[free] = 1-sum(f)
            if lo[free]-GUARD<=f[free]<=hi[free]+GUARD:
                best = max(best,sum(x*x for x in f))
    return min(1.0,best+GUARD)


def triangle_possible(lo,hi,coeff,v):
    small = [c*math.sqrt(max(0,x)) for c,x in zip(coeff,lo)]
    large = [c*math.sqrt(max(0,x)) for c,x in zip(coeff,hi)]
    lower = max([0.0]+[small[i]-sum(large[j] for j in range(4) if j!=i)
                              for i in range(4)])
    return lower<=math.sqrt(v)+GUARD or sum(large)+GUARD>=math.sqrt(1-v)


def triangle_bound(m,R,nodes=20000):
    if not math.isfinite(R) or not 0<=R<=2/3 or nodes<1:
        raise ValueError('requires 0<=R<=2/3 and positive node budget')
    if wo.orthogonality_error(m)>1e-12:
        raise ValueError('orthogonal real network required')
    v = wo.root(R)
    heap = []
    serial = 0
    def push(lo,hi,j):
        nonlocal serial
        box = simplex_box(lo,hi)
        if box is None:
            return
        lo,hi = box
        if not triangle_possible(lo,hi,[abs(row[j]) for row in m],v):
            return
        serial += 1
        heapq.heappush(heap,(-purity_cap(lo,hi),serial,lo,hi,j))
    for j in range(4):
        weights = [row[j]**2 for row in m]
        if v<=min(weights) and max(weights)<=1-v:
            hi = [max(a,b) for a,b in zip(wo.caps_at(weights,v),wo.caps_at(weights,1-v))]
        else:
            hi = [1.0]*4
        push([0.0]*4,hi,j)
    visited = 0
    while heap and visited<nodes:
        entry = heapq.heappop(heap)
        _,_,lo,hi,j = entry
        k = max(range(4),key=lambda i:hi[i]-lo[i])
        if hi[k]-lo[k]<1e-12:
            heapq.heappush(heap,entry)
            break
        mid = (lo[k]+hi[k])/2
        a,b = list(hi),list(lo)
        a[k],b[k] = mid,mid
        push(lo,a,j)
        push(b,hi,j)
        visited += 1
    if not heap:
        raise ArithmeticError('empty relaxation; inspect numerical guard')
    return max(0.0,1+heap[0][0]-GUARD),visited,len(heap)


def separable_pure_bound(fig,R):
    if fig not in (11,12) or not math.isfinite(R) or R<0:
        raise ValueError('invalid figure/R')
    return max(0.0,.75*(1-R)-GUARD) if fig==11 else 0.0


def separable_mixed_bound(fig,R):
    if fig not in (11,12) or not math.isfinite(R) or R<0:
        raise ValueError('invalid figure/R')
    return max(0.0,.75*(1-math.sqrt(R))-GUARD) if fig==11 else 0.0


def run(output,nodes=20000):
    source = CONTROL/'results/w-output-20261215/comparison.csv'
    with source.open(encoding='utf-8',newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['arm']=='1'
                and r['cut'] in ('separable','1+3')]
    if len(rows)!=25:
        raise ValueError('expected 18 separable and 7 1+3 distinct points')
    records = []
    for r in rows:
        fig,R,paper = int(r['figure']),float(r['R']),float(r['paper'])
        old,mixed,upper = map(float,(r['lower_bound'],r['mixture_lower_bound'],r['feasible_upper']))
        bound = separable_pure_bound(fig,R)
        visited,pending = 0,0
        if r['cut']=='1+3':
            bound,visited,pending = triangle_bound(wo.output_matrix(fig,0),R,nodes)
        pure = max(old,mixed,bound)
        newmixed = max(mixed,separable_mixed_bound(fig,R)) if r['cut']=='separable' else mixed
        if pure>upper+1e-8:
            raise ArithmeticError('lower bound exceeds archived feasible ket')
        records.append(dict(figure=fig,cut=r['cut'],R=R,paper=paper,
            old_pure_lower=old,new_pure_lower=pure,pure_gain=pure-old,
            old_mixed_lower=mixed,new_mixed_lower=newmixed,mixed_gain=newmixed-mixed,
            old_upper=upper,new_upper=upper,upper_gain=0.0,
            pure_difference=pure-paper,mixed_difference=newmixed-paper,
            upper_difference=upper-paper,pure_excluded=pure>paper+.02+GUARD,
            mixed_excluded=newmixed>paper+.02+GUARD,nodes=visited,pending_boxes=pending))
    metrics = dict(paper_reproduced=False,q=.1,tolerance=.02,
        scope='25 distinct output/eq30 points; four equivalent arms; excludes 2+2',
        source=str(source.relative_to(CONTROL)),
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        node_budget_per_1plus3=nodes,arithmetic_guard=GUARD,
        limitations=['1+3 triangle refinement applies only to pure states; separable mixture uses its own bound.',
            'Fig12 separable bound unchanged.',
            'Binary64 guard is not formal directed rounding.',
            'Archived feasible pure upper states reused; no new upper search.',
            'Archived digitisation and protocol reused without new extraction.'],
        pure_excluded=sum(r['pure_excluded'] for r in records),
        mixed_excluded=sum(r['mixed_excluded'] for r in records),records=records)
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(metrics,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    with output.with_name('comparison.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    return metrics


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--nodes',type=int,default=20000)
    args = parser.parse_args()
    result = run(args.output,args.nodes)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},allow_nan=False))
