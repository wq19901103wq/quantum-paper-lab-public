"""Fern & Whaley Fig. 3, both single repetition code envelopes, n=1..1500."""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import numpy as np

import fern_hashing as hashing

HERE = hashing.HERE.with_name('fern-single-20261217')
LENGTHS = np.arange(1, 1501)
HALF = LENGTHS // 2
ODD = LENGTHS % 2
LN2 = math.log(2)
RADIUS = hashing.RADIUS


@lru_cache(maxsize=1)
def coefficients():
    """C(n,w-r)/C(n,w), w=floor(n/2). Entries beyond w stay zero."""
    center = np.array([math.log(math.comb(n, n//2) / (1 << n)) for n in range(1, 1501)])
    ratios = np.ones((1500, 751))
    for r in range(1, 751):
        ratios[:, r] = ratios[:, r-1]*np.maximum(HALF-r+1, 0)/(LENGTHS-HALF+r)
    return center, ratios


def log_entropy(x):
    """Log of conditional bit entropy. Factor out a central string probability.

    For readout weight w-r the less likely string has mass t. Its complement
    has mass t exp(a), where a = (2r+n%2) log((1-x)/x). Their contribution in
    nats is t [a + (1+exp(a))log(1+exp(-a))]. Standalone t can underflow.
    """
    if not 0 < x < .5:
        raise ValueError('interior probability required')
    center, ratios = coefficients()
    odds = math.log1p(-x)-math.log(x)
    ln_mass = center + HALF*math.log(4*x*(1-x)) + ODD*math.log(2*x)
    r = np.arange(751)
    weights = np.exp(-r*odds)/LN2
    sums = np.empty(1500)
    for odd in (0, 1):
        a = (2*r+odd)*odds
        t = np.exp(-a)
        # log1p(t)/t tends to one. Avoid dividing by zero after underflow.
        log = np.log1p(t)
        g = a + log + np.divide(log, t, out=np.ones_like(t), where=t>1e-15)
        if not odd:
            g[0] /= 2  # central strings of even length are counted twice
        sums[1-odd::2] = np.einsum('ij,j->i', ratios[1-odd::2], weights*g)
    return np.minimum(0., ln_mass+np.log(sums))


def log_bias(log_h):
    """Solve 1-h2((1-b)/2)=H for log b, including very small H."""
    out = (log_h+math.log(2*LN2))/2
    # Remaining terms relative to b^2/(2 ln 2) are O(b^2), below 1e-16 here.
    mask = log_h > -40
    h = np.exp(log_h[mask])
    lo, hi = np.sqrt(h), np.minimum(1., np.sqrt((2*LN2)*h))
    for _ in range(54):
        b = (lo+hi)*.5
        with np.errstate(divide='ignore', invalid='ignore'):
            v = ((1+b)*np.log1p(b)+(1-b)*np.log1p(-b))/(2*LN2)
        v = np.where(b==1, 1., v)
        t = b*b
        series = t*(1+t*(1/6+t*(1/15+t*(1/28+t/45))))/(2*LN2)
        below = np.where(b<.02, series, v)<h
        lo, hi = np.where(below, b, lo), np.where(below, hi, b)
    out[mask] = np.log((lo+hi)*.5)
    return out


def thresholds(x):
    if x == 0 or x == .5:
        return np.full(1500, .5-x)
    return -.5*np.expm1(log_bias(log_entropy(x))/LENGTHS)


@lru_cache(maxsize=2048)
def optimum(x):
    z = thresholds(x)
    best = int(np.argmax(z))
    if not np.isfinite(z).all() or z[best] < z[0]:
        raise ArithmeticError('invalid envelope')
    return float(z[best]), (None if x in (0., .5) else best+1)


def touches(x, z, sx, sz):
    """Intersect a monotone envelope with a disk in the original EPS frame."""
    gap = optimum(x)[0]-z
    if abs(gap) <= RADIUS*sz:
        return True
    sign = 1 if gap > 0 else -1

    def reached(u, v):
        a = min(.5, max(0., x+sign*u*sx))
        return sign*(optimum(a)[0]-z) <= v*sz

    def height(u):
        return math.sqrt(max(0., RADIUS**2-u*u))

    todo = [(0., RADIUS)]
    while todo:
        lo, hi = todo.pop()
        if not reached(hi, height(lo)):
            continue
        mid = (lo+hi)*.5
        if any(reached(u, height(u)) for u in (lo, mid, hi)):
            return True
        if hi-lo < 1e-9:
            raise ArithmeticError('unresolved contact')
        todo.extend(((lo, mid), (mid, hi)))
    return False


def extract(folder):
    panels = {}
    for name in ('ind', 'inds'):
        raw = (folder/(name+'.eps')).read_bytes()
        panels[name] = dict(sha256=hashlib.sha256(raw).hexdigest(),
                            bit=hashing.extract(raw, 1), phase=hashing.extract(raw, 2))
    return panels


def measure(panel, kind, points):
    left, bottom, w, h = hashing.FRAMES['v3', panel]
    origin, span = (0., .5) if panel == 'ind' else (.1, .03)
    dx, dz = span/w, span/h
    if len(points) != (100 if panel == 'ind' else 8):
        raise ValueError('unexpected point count')
    for i, (u, v) in enumerate(points):
        if panel == 'inds' and i in (0, len(points)-1):
            continue
        qx, qz = origin+(u-left)*dx, origin+(v-bottom)*dz
        x, z, sx, sz = (qx, qz, dx, dz) if kind=='bit' else (qz, qx, dz, dx)
        best, n = optimum(x)
        yield dict(panel=panel, kind=kind, index=i, eps_x=u, eps_z=v, qx=qx, qz=qz,
                   fixed='qX' if kind=='bit' else 'qZ', x=x, paper=z, local=best,
                   delta_pp=100*(best-z), best_n=n, hashing=hashing.ordinate(x),
                   axis_difference_eps=(best-z)/sz, within=touches(x,z,sx,sz))


def transition():
    """The winning lengths switch between adjacent zoom knots 22 and 23."""
    lo, hi = .1112, .1163
    for _ in range(44):
        mid = (lo+hi)/2
        z = thresholds(mid)
        if z[4] > z[6]:
            lo = mid
        else:
            hi = mid
    x = (lo+hi)/2
    return dict(x=x, z=optimum(x)[0], left=optimum(x-1e-8)[1], right=optimum(x+1e-8)[1])


def smoothing(rows):
    """Use the hashing curve's fixed, post-hoc control mesh. Do not refit."""
    ctrl = [(i/10000, *optimum(i/10000)) for i in range(1, 5000)]
    ctrl[1313:1313] = [ctrl[1312]]*2
    points, contributions = [], []
    for i in range(100):
        w = hashing.weights(i)
        if i in (22, 23):
            contributions.append(dict(knot=i, weight_n5=math.fsum(p for j,p in w if ctrl[j][2]==5),
                                      weight_n7=math.fsum(p for j,p in w if ctrl[j][2]==7)))
        points.append(tuple(math.fsum(ctrl[j][a]*p for j,p in w) for a in (0,1)))
    for r in rows:
        wide = r['panel']=='ind'
        k = r['index'] if wide else r['index']+19
        x, z = points[k][::1 if r['kind']=='bit' else -1]
        l, b, w, h = hashing.FRAMES['v3',r['panel']]
        start, span = (0., .5) if wide else (.10,.03)
        du = l+w*(x-start)/span-r['eps_x']
        dv = b+h*(z-start)/span-r['eps_z']
        r.update(smooth_dx_eps=du, smooth_dz_eps=dv, smooth_rounded=max(abs(du),abs(dv))<=.5,
                 smooth_within=math.hypot(du,dv)<=RADIUS)
    return contributions


def plot(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8))
    fig.subplots_adjust(left=.08, right=.98, bottom=.16, top=.80, wspace=.28)
    fig.suptitle('Fern & Whaley  |  Single repetition codes', x=.08, ha='left', size=16, weight='bold')
    for ax in (left, right):
        ax.spines[['right','top']].set_visible(False)
        ax.grid(axis='y', color='#dbe4ea', alpha=.65)
        ax.set_axisbelow(True)
    left.set_title('Overview   /   100 vertices per curve', loc='left', pad=12)
    right.set_title('Zoom   /   six interior vertices per curve', loc='left', pad=12)
    for kind, color, title, marker in [('bit','#008466','Bit flip','o'),('phase','#3559b8','Phase flip','s')]:
        group = [r for r in rows if r['kind']==kind]
        wide = [r for r in group if r['panel']=='ind']
        zoom = [r for r in group if r['panel']=='inds']
        x, z = ([100*r[k] for r in wide] for k in ('x','local'))
        left.plot(*( (x,z) if kind=='bit' else (z,x) ), color=color, label=title)
        left.scatter([100*r['qx'] for r in wide], [100*r['qz'] for r in wide],
                     s=12, facecolors='white', edgecolors=color, marker=marker, linewidths=.7)
        right.plot([100*r['x'] for r in zoom], [r['delta_pp'] for r in zoom],
                   marker=marker, color=color, label=title, lw=1.5)
    left.set(xlabel='Bit flip probability (%)', ylabel='Phase flip probability (%)',
             xlim=(-.4,50.5), ylim=(-.4,50.5))
    left.text(.94,.85,'Lines   model\nMarks   paper',transform=left.transAxes,ha='right',size=10)
    left.legend(frameon=False,loc='center right')
    right.axhline(0,color='#4d606d',lw=1)
    right.set(xlabel='Fixed marginal, bit or phase (%)', ylabel='Model minus paper (percentage points)',
              ylim=(-.0055,.00025))
    right.legend(frameon=False,loc='upper right',bbox_to_anchor=(1,.93))
    fig.savefig(output, dpi=150)
    plt.close(fig)


def calculate(panels):
    groups, rows = [], []
    for panel in ('ind', 'inds'):
        for kind in ('bit', 'phase'):
            values = list(measure(panel, kind, panels[panel][kind]))
            passed = sum(r['within'] for r in values)
            groups.append(dict(panel=panel, kind=kind, passed=passed, count=len(values),
                               compatible=passed==len(values)))
            rows.extend(values)
    mix = smoothing(rows)
    for g in groups:
        selected = [r for r in rows if (r['kind'], r['panel']) == (g['kind'], g['panel'])]
        for key in ('smooth_rounded','smooth_within'):
            g[key] = sum(r[key] for r in selected)
    return dict(paper_reproduced=False, figure='3, single repetition codes only', limit=1500,
                radius=RADIUS, groups=groups, switch=transition(), post_hoc_weights=mix, comparisons=rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--eps', type=Path, help='path to original v3 ind.eps and inds.eps')
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--plot', action='store_true')
    args = ap.parse_args()
    panels = json.loads((HERE/'vertices.json').read_text())
    if args.eps and panels != extract(args.eps):
        raise ValueError('different source or vertices')
    report = calculate(panels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(report['comparisons'][0]), lineterminator='\n')
        w.writeheader()
        w.writerows(report['comparisons'])
    if args.plot:
        plot(report['comparisons'], args.output.with_name('comparison.png'))
