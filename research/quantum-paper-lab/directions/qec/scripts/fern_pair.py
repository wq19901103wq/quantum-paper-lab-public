"""Fern & Whaley Fig. 3. Optimize both orders of the two repetition codes."""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import numpy as np

import fern_single as single
from fern_single import hashing

HERE = single.HERE.with_name('fern-pair-20261217')
N = np.arange(1,9)
M = np.arange(1,220)
LN2 = math.log(2)
EPS = 2e-11


def info(x, terms=128):
    """Lower/upper series bounds for parity information given all inner flags."""
    j = np.arange(1,terms+1)[:,None]
    coef = 1/(LN2*2*j*(2*j-1))
    lo, hi = [], []
    for n in N:
        k = np.arange(n//2+1)
        a, b = x**k*(1-x)**(n-k), x**(n-k)*(1-x)**k
        p = np.array([math.comb(n,w) for w in k])*(a+b)*np.where(2*k==n,.5,1.)
        log_bias2 = 2*np.log1p(-2*b/(a+b), where=a>b, out=np.full_like(a,-np.inf))
        moments = np.exp(j*log_bias2) @ (p/p.sum())
        full = (coef*moments[:,None]**M).sum(axis=0)
        lo.append(full)
        # Positive series, coefficient sum one and nonincreasing moments.
        hi.append(full+(1-coef.sum())*moments[-1]**M)
    # No inner flags for n=1. Evaluate the parity of m independent flips directly.
    bias = np.exp(M*math.log1p(-2*x))
    lo[0] = hi[0] = ((1+bias)*np.log1p(bias)+(1-bias)*np.log1p(-bias))/(2*LN2)
    return np.array(lo), np.array(hi)


def hz(z):
    """Outer phase entropy for each n,m. Same central expansion as the single code."""
    q = (-np.expm1(np.log1p(-2*z)*N)*.5)[:,None]
    center, ratios = single.coefficients()
    odds = np.log1p(-q)-np.log(q)
    mass = np.exp(center[:219]+(M//2)*np.log(4*q*(1-q))+(M%2)*np.log(2*q))
    a = odds*np.arange(220)
    t = np.exp(-a)
    g = (a+np.log1p(t)+np.log1p(t)/t)/LN2
    g[:,0] *= .5
    out = np.empty_like(mass)
    for odd in (0,1):
        # The entropy kernel is indexed by 2r+odd, the mass ratio only by r.
        out[:,1-odd::2] = np.einsum('ij,bj->bi', ratios[1-odd:219:2,:110],
                                     g[:,odd::2]*t[:,:110])
    return mass*out


@lru_cache(maxsize=4096)
def optimum(x):
    if x==0:
        return .5, None, None
    if not 0 < x < .14:
        raise ValueError('outside Fig. 3 two-layer sampling range')
    lower, upper = info(x)
    # Every sampled boundary is inside these limits. Explicitly verify both.
    lo, hi = .08, .499999
    if not np.any(hz(lo)<lower) or np.any(hz(hi)<=upper):
        raise ArithmeticError(('no bracket',x))
    for _ in range(40):
        mid = (lo+hi)/2
        if np.any(hz(mid)<lower):
            lo = mid
        else:
            hi = mid
    # A unique candidate at the lower endpoint and none at the upper endpoint
    # certify length selection up to the series remainder and floating precision.
    possible = np.argwhere(hz(lo-EPS) <= upper)
    if len(possible)!=1 or np.any(hz(hi+EPS) <= upper):
        raise ArithmeticError(('ambiguous envelope',x,possible.tolist()))
    n, m = possible[0]+1
    return (lo+hi)/2, int(n), int(m)


def measure(panel,kind,points):
    l,b,w,h = hashing.FRAMES['v3',panel]
    origin,span = (0.,.5) if panel=='ind' else (.1,.03)
    sx,sz = span/w, span/h
    if len(points)!=(100 if panel=='ind' else 23):
        raise ValueError('vertex count')
    for i,(u,v) in enumerate(points):
        if panel=='inds' and i in (0,22):
            continue
        qx,qz = origin+sx*(u-l), origin+sz*(v-b)
        x,z,dx,dz = (qx,qz,sx,sz) if kind=='bit' else (qz,qx,sz,sx)
        best,n,m = optimum(x)
        yield dict(panel=panel,inner=kind,index=i,eps_x=u,eps_z=v,qx=qx,qz=qz,
                   fixed='qX' if kind=='bit' else 'qZ',x=x,paper=z,local=best,
                   delta_pp=100*(best-z),n=n,m=m,within=touches(x,z,dx,dz))


def touches(x, z, sx, sz):
    """Bound the distance to the decreasing envelope with shrinking rectangles."""
    if abs(optimum(x)[0]-z)+EPS < sz*hashing.RADIUS:
        return True
    def dist(a,b):
        return (0. if a<=0<=b else min(abs(a),abs(b)))**2
    stack = [(max(-x/sx,-hashing.RADIUS),hashing.RADIUS)]
    while stack:
        left, right = stack.pop()
        def residual(t):
            return (optimum(max(0.,x+t*sx))[0]-z)/sz
        if dist(left,right)+dist(residual(right)-EPS/sz,residual(left)+EPS/sz)>hashing.RADIUS**2:
            continue
        mid = (left+right)/2
        if math.hypot(mid,abs(residual(mid))+EPS/sz)<hashing.RADIUS:
            return True
        if right-left < 1e-8:
            raise ArithmeticError('unresolved contact')
        stack.extend([(left,mid),(mid,right)])
    return False


def extract(folder):
    panels = {}
    for name in ('ind','inds'):
        raw = (folder/(name+'.eps')).read_bytes()
        panels[name] = dict(sha256=hashlib.sha256(raw).hexdigest(),
                            bit=hashing.extract(raw,3),phase=hashing.extract(raw,4))
    return panels


def smooth(rows):
    """Post-hoc Bernstein curve. Grid inferred from the right panel's sampling axis."""
    ctrl = [(i/10000, *optimum(i/10000)) for i in range(1,1345)]
    points = []
    for i in range(100):
        if i in (0,99):
            points.append(ctrl[0 if i==0 else -1][:2])
            continue
        p = i/99
        weights = [math.exp(math.log(math.comb(1343,k))+k*math.log(p)
                            +(1343-k)*math.log1p(-p)) for k in range(1344)]
        total = math.fsum(weights)
        points.append(tuple(math.fsum(a[j]*v for a,v in zip(ctrl,weights))/total
                            for j in (0,1)))
    for r in rows:
        wide = r['panel']=='ind'
        i = r['index'] if wide else r['index']+73
        x,z = points[i][::1 if r['inner']=='bit' else -1]
        l,b,w,h = hashing.FRAMES['v3',r['panel']]
        origin,span = (0.,.5) if wide else (.1,.03)
        du = l+w*(x-origin)/span-r['eps_x']
        dv = b+h*(z-origin)/span-r['eps_z']
        r.update(smooth_dx_eps=du,smooth_dz_eps=dv,
                 smooth_rounded=max(abs(du),abs(dv))<=.5,
                 smooth_within=math.hypot(du,dv)<=hashing.RADIUS)
    return [dict(x=x,inner=n,outer=m) for i,(x,z,n,m) in enumerate(ctrl)
            if i==0 or n!=ctrl[i-1][2]]


def calculate(panels):
    groups,rows = [],[]
    for panel in ('inds','ind'):
        for kind in ('bit','phase'):
            section = list(measure(panel,kind,panels[panel][kind]))
            within = sum(r['within'] for r in section)
            groups.append(dict(panel=panel,inner=kind,count=len(section),passed=within,
                               compatible=within==len(section)))
            rows.extend(section)
    switches = smooth(rows)
    for g in groups:
        for key in ('smooth_rounded','smooth_within'):
            g[key] = sum(r[key] for r in rows if (r['panel'],r['inner'])==(g['panel'],g['inner']))
    return dict(paper_reproduced=False,figure='3, two-layer codes only',n_max=8,m_max=219,
                radius=hashing.RADIUS,post_hoc_grid_switches=switches,groups=groups,comparisons=rows)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--eps',type=Path)
    ap.add_argument('--output',required=True,type=Path)
    args = ap.parse_args()
    panels = json.loads((HERE/'vertices.json').read_text())
    if args.eps and panels!=extract(args.eps):
        raise ValueError('different EPS inputs')
    result = calculate(panels)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(result['comparisons'][0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
