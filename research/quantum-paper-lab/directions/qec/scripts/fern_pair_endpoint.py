"""Post-hoc check of the two-layer Fig. 3 plotting grid with a single-code fallback."""
import argparse
import json
import math
from pathlib import Path
import numpy as np

from fern_pair import HERE, extract, hashing, optimum, single


def fallback(x, strict):
    """Compare lengths 220..1500 for the outer code alone by reversing the axes."""
    def residual(z):
        return single.thresholds(z)[219:] - x
    # For each m the swapped single-code boundary is decreasing in z.
    if residual(strict-3e-11).max() < 0:
        return strict, None
    if residual(strict+3e-11).max() <= 0:
        raise ArithmeticError('ambiguous comparison')
    lo, hi = strict, .5
    for _ in range(42):
        mid = (lo+hi)/2
        if residual(mid).max() > 0:
            lo = mid
        else:
            hi = mid
    winner = np.flatnonzero(residual(lo-1e-12) > 0)
    if len(winner) != 1:
        raise ArithmeticError('ambiguous length')
    return (lo+hi)/2, 220+int(winner[0])


def possible_lengths(version, panels):
    """Intersect both orientations' rounding intervals at the first grid value."""
    lower, upper = 0., .5
    l, b, w, h = hashing.FRAMES[version, 'ind']
    bit, phase = (panels['ind'][kind][0] for kind in ('bit', 'phase'))
    for i, a, size in ((bit[1], b, h), (phase[0], l, w)):
        lower = max(lower, (i-.5-a)/(2*size))
        upper = min(upper, (i+.5-a)/(2*size))
    if abs(l+2*w*.0001-bit[0]) > .5 or abs(b+2*h*.0001-phase[1]) > .5:
        raise ValueError('grid origin differs')
    ok = (single.thresholds(lower) >= .0001) & (single.thresholds(upper) < .0001)
    return (1+np.flatnonzero(ok)).tolist()


def sample(control, i):
    """Bernstein average at i/99 using exact integer binomial masses."""
    degree = len(control)-1
    if i in (0, 99):
        return control[0 if i==0 else -1]
    mass = (99-i)**degree
    total = 99**degree
    weights = []
    for k in range(degree+1):
        weights.append(mass/total)
        mass = mass*(degree-k)*i//((k+1)*(99-i))
    return [math.fsum(w*r[j] for w, r in zip(weights, control)) for j in range(3)]


def evaluate(points, version, panel, kind, vertices):
    l, b, w, h = hashing.FRAMES[version, panel]
    wide = panel == 'ind'
    start, span = (0., .5) if wide else (.1, .03)
    errors = []
    for i, (u,v) in enumerate(vertices):
        if not wide and i in (0,22):
            continue
        x, strict, union = points[i if wide else i+73]
        def offset(z):
            qx,qz = (x,z) if kind=='bit' else (z,x)
            return [l+w*(qx-start)/span-u, b+h*(qz-start)/span-v]
        errors.append(dict(index=i, strict=offset(strict), union=offset(union)))
    if len(errors) != (100 if wide else 21):
        raise ValueError('unexpected vertex count')
    def scores(key):
        distances = [math.hypot(*r[key]) for r in errors]
        return dict(rounded=sum(max(map(abs,r[key]))<=.5 for r in errors),
                    within=sum(d<=hashing.RADIUS for d in distances), maximum=max(distances))
    return dict(version=version, panel=panel, inner=kind, count=len(errors),
                strict=scores('strict'), union=scores('union'), offsets_eps=errors)


def calculate(versions):
    control, changed = [], []
    for j in range(1,1345):
        x = j/10000
        z, n, m = optimum(x)
        best, length = fallback(x, z)
        control.append([x,z,best])
        if length:
            changed.append(dict(x=x, n=n, m=m, strict=z, single_m=length, union=best))
    points = [sample(control,i) for i in range(100)]
    groups = [evaluate(points,v,p,k,data[p][k]) for v,data in versions.items()
              for p in ('ind','inds') for k in ('bit','phase')]
    return dict(post_hoc=True, paper_reproduced=False,
                lengths_at_first_point={v: possible_lengths(v,data) for v,data in versions.items()},
                changed=changed, groups=groups)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',type=Path,help='root containing v2 and v3 EPS folders')
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    versions = {v:json.loads((HERE/f).read_text()) for v,f in
                [('v3','vertices.json'), ('v2','vertices-v2.json')]}
    if args.sources and any(extract(args.sources/v)!=data for v,data in versions.items()):
        raise ValueError('different EPS inputs')
    result = calculate(versions)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
