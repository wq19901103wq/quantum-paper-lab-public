"""Independent comparison to Lougovski et al., arXiv:0903.0851v1.

Uses the worker's ideal-state solver and network. For the device examples
compare finite real-amplitude searches, varying one input vs one internal arm.
"""
from collections import defaultdict
import csv
import itertools
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import w_state_verification as w

Q = .1


def interp(x, points):
    xs, ys = np.asarray(points).T
    assert xs[0]-1e-10 <= x <= xs[-1]+1e-10
    return np.interp(x, xs, ys)


def ideal(k, label, x):
    if k in range(3, 9):
        cut, q = {3: ('separable', Q), 4: ('2+2', Q), 5: ('1+3', Q),
                  6: ('1+3', .4), 7: ('1+3', .7), 8: ('1+3', .9)}[k]
        if label == 'hull':
            return interp(x, w.hull([(a['r'], a['delta']) for a in w.curve(q, cut)]))
        return w.value(q, x, cut)
    name, cut = label.split('/')
    q = float(name) if k == 9 else Q
    if cut == 'separable':
        # Red in Fig.9 is linear in R, not the black pure-state family in Fig.3.
        return interp(x, w.hull([(a['R'], a['delta']) for a in w.curve(q, cut)]))
    r = ((1-q)-np.sqrt((1-q)**2-1.5*q*q*x))/2
    return w.value(q, r, cut)


def apparatus(k, location):
    power = 1 if k == 10 else .6
    reflectance = .5 if k == 11 else .55
    m = np.array(w.network(reflectance, power if location.startswith('internal') else 1))
    if location.startswith('input'):
        m[:,0] *= np.sqrt(power)
    if location.endswith('_eq30'):
        m /= np.linalg.norm(m, axis=1, keepdims=True)
    return m


def variance_and_descent(y, projectors):
    # Eq.30 normalizes each projector. For nonorthogonal projectors the
    # probabilities need not sum to one. Keep this distinct from conditioning
    # on a click in the whole network. Return -1/4 of the gradient in y.
    if projectors:
        return (y*y*(1-y*y)).sum(1), y**3 - .5*y
    norm2 = (y*y).sum(axis=1,keepdims=True)
    purity = (y**4).sum(axis=1,keepdims=True)/norm2**2
    return 1-purity[:,0], y**3/norm2**2 - purity*y/norm2


def product_envelope(m, n, projectors):
    # Grid of amplitude magnitudes and all relative signs, plus inputs with
    # one bright detector. Solve q = s/product(1 + s*|a_j|^2) on small branch.
    a = np.array([[i,j,k,n-i-j-k] for i in range(n+1) for j in range(n-i+1)
                  for k in range(n-i-j+1)], dtype=float)
    signs = np.array([(1,)+s for s in itertools.product([-1,1],repeat=3)])
    a = np.vstack([(a[None]*signs[:,None]).reshape(-1,4), np.linalg.inv(m).T, m])
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    s = np.full(len(a), Q)
    for _ in range(24):
        s = Q*np.prod(1+s[:,None]*a**2, axis=1)
    p = Q/s
    # Sum the two-, three- and four-excitation probabilities directly,
    # avoiding cancellation at r=0.
    weights = s[:,None]*a**2
    assert np.max(abs(p*np.prod(1+weights,axis=1)-1)) < 1e-12
    r = p*sum(np.prod(weights[:,group],axis=1)
              for size in (2,3,4) for group in itertools.combinations(range(4),size))
    R = 8*p*r/(3*Q**2)
    # Equal abscissas keep only the lowest variance.
    low = {}
    for x, y in zip(R, variance_and_descent(a @ m.T, projectors)[0]):
        x = round(x, 12)
        low[x] = min(y, low.get(x, 1.))
    return w.hull(sorted(low.items()))


def bisect_boundary(m, size, R, iters, projectors):
    # Block weights solve v(1-v)=pr/q^2. Enumerate all mode partitions and
    # both roots. Optimize orientations via projected gradient ascent on
    # conditional click purity. Starts from each detector and fixed signed
    # directions. This is a constrained search, not a global certificate.
    masks = np.array([[j in group for j in range(4)]
                      for group in itertools.combinations(range(4),size)])
    starts = np.vstack([m, np.linalg.inv(m).T, list(itertools.product([-1,1],repeat=4))])
    mask = np.repeat(masks, len(starts)*2, axis=0)
    v = (1-np.sqrt(1-1.5*R))/2
    u = np.tile(np.repeat([v,1-v],len(starts)),len(masks))
    def project(a):
        left = (a*a*mask).sum(axis=1)
        right = (a*a*~mask).sum(axis=1)
        return a * np.where(mask, np.sqrt(u/np.maximum(left,1e-20))[:,None],
                            np.sqrt((1-u)/np.maximum(right,1e-20))[:,None])
    a = project(np.tile(starts,(2*len(masks),1)))
    best = 1.
    for _ in range(iters):
        y = a @ m.T
        var, descent = variance_and_descent(y,projectors)
        best = min(best, var.min())
        grad = descent @ m
        a = project(a + .6*grad)
    return float(best)


def device(k, cut, x, location, n, envelopes):
    m = apparatus(k, location)
    projectors = location.endswith('_eq30')
    if cut == 'separable':
        key = k,location,n
        if key not in envelopes:
            envelopes[key] = product_envelope(m,n,projectors)
        return interp(x, envelopes[key])
    return bisect_boundary(m, int(cut[0]), x, 2*n, projectors)


def main():
    metrics = defaultdict(list)
    convergence = []
    envelopes = {}
    alternatives = ('input','internal_eq30','input_eq30')
    sensitivity = defaultdict(list)
    with open('original.csv') as f, open('w_comparison.csv','w',newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(['figure','series','x','paper','computed','abs_error','grid_change',*alternatives])
        for row in csv.DictReader(f):
            if not row['figure'].isdigit():
                continue
            k, label = int(row['figure']), row['series']
            x, y = float(row['x']), float(row['paper'])
            change = ''
            alt = ['']*len(alternatives)
            if label.startswith('device'):
                cut = label.split('/')[1]
                small, val = [device(k, cut, x, 'internal', n, envelopes) for n in (24,48)]
                change = abs(val-small)
                convergence.append(change)
                if k != 10:
                    alt = [device(k,cut,x,loc,48,envelopes) for loc in alternatives]
                    for loc, pred in zip(alternatives,alt):
                        sensitivity[f'{k} {loc}'].append(abs(y-pred))
            else:
                val = ideal(k,label,x)
            err = abs(y-val)
            key = f'{k} '+('device' if label.startswith('device') else 'ideal')
            metrics[key].append(err)
            writer.writerow([k,label,x,y,val,err,change,*alt])
    def stats(data):
        return {key:dict(n=len(e),within=int(sum(x<=.02 for x in e)),worst=max(e))
                for key,e in data.items()}
    result = dict(tests=w.tests(),max_refinement_change=max(convergence),
                  series=stats(metrics), diagnostics_only=stats(sensitivity))
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
