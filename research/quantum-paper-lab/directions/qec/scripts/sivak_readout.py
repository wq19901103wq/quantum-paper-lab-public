"""Sivak Fig. 5b: test count resolution and reuse the same ten-cycle failures."""
import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np

from read_sivak_fig5 import FIGURE
from sivak_scaling import DATA, DISTANCES, read, write_csv

METHODS = ('parity', 'any', 'linear', 'raw')
N = 500_000_000
TOL = 3e-5
BUDGETS = sorted({m*10**p for p in range(3, 10) for m in (1, 2, 5)
                  if m*10**p <= 10**9} | {2**p for p in range(10, 30)})


def transform(rate, method, inverse=False):
    """L -> f, or f -> L if inverse. Raw is a whole-memory negative control."""
    if method == 'raw':
        return rate
    power = .1 if inverse else 10
    if method == 'linear':
        return rate*power
    factor = {'parity': 2, 'any': 1}[method]
    return -np.expm1(power*np.log1p(-factor*rate))/factor


def bounds(rate, method, n):
    low = n*transform(rate*(1-TOL), method)
    high = n*transform(rate*(1+TOL), method)
    return low, high, high-low <= .5, np.ceil(low) <= np.floor(high)


def counts(b, out):
    # Red lines are repeated on every CSV row. Count each exactly once.
    points = [(r.d, r.epoch, r.ler) for r in b]
    for d in DISTANCES:
        floor, = np.unique(b.floor[b.d == d])
        points.append((d, -1, floor))
    d, epoch, rate = np.array(points).T
    groups = [('late', 15, (d == 15) & (epoch >= 360))]
    groups += [('early' if i == 15 else 'curve', i,
                (d == i) & (epoch >= 0) & ((i != 15) | (epoch < 360))) for i in DISTANCES]
    groups += [('ideal', i, (d == i) & (epoch < 0)) for i in DISTANCES]
    rows, detail = [], []
    for method in METHODS:
        for n in BUDGETS:
            low, high, valid, match = bounds(rate, method, n)
            for name, i, mask in groups:
                rows.append(dict(method=method, N=n, group=name, d=i, total=sum(mask),
                                 resolved=sum(valid & mask), incompatible=sum(valid & mask & ~match)))
            if n == N:
                for j in np.flatnonzero(valid):
                    k = n*transform(rate[j], method)
                    detail.append(dict(method=method, N=n, d=int(d[j]), epoch=int(epoch[j]),
                                       L=rate[j], low=low[j], count=k, high=high[j],
                                       nearest=round(k), compatible=int(match[j])))
    write_csv(out/'counts.csv', rows)
    write_csv(out/'resolved.csv', detail)


def endpoints(joint):
    rows = []
    for r in joint:
        f = r.failures/r.shots
        if not np.isclose(transform(f, 'parity', True), r.ler, rtol=1e-12, atol=0):
            raise ValueError('Parity formula does not recover original L')
        x_ok = abs(r.physical/r.paper_x0-1) <= .05 if r.epoch == 0 else r.physical <= r.x500+1e-13
        for method in METHODS:
            # Reuse the Wilson limits from joint.csv, converting back to f first.
            lo, hi = transform(transform(np.array([r.lo, r.hi]), 'parity'), method, True)
            ler = transform(f, method, True)
            rel = ler/r.paper_L-1
            l_ok = abs(rel) <= .20 and r.failures >= 25
            rows.append(dict(mode=r.mode, method=method, d=r.d, epoch=r.epoch,
                             failures=r.failures, shots=r.shots, f=f, paper_L=r.paper_L,
                             ler=ler, lo=lo, hi=hi, delta=ler-r.paper_L, relative_L=rel,
                             x_ok=int(x_ok), L_ok=int(l_ok), both=int(x_ok and l_ok)))
    return rows


def geometry(pdf, b):
    """Sensitivity to common offsets: fit tick and marker positions with one slope."""
    import pymupdf
    from scipy.optimize import linprog
    if sha256(pdf.read_bytes()).hexdigest() != FIGURE:
        raise ValueError('Expected figures/fig5.pdf from the arXiv v4 source')
    with pymupdf.open(pdf) as doc:
        page = doc[0]
        objects = page.get_drawings()
        height = page.rect.height
    if len(objects) != 1412:
        raise ValueError('Unexpected object order. Use PyMuPDF 1.28.2')
    pts = b[bounds(b.ler, 'linear', N)[2]]
    indices = list(range(820, 832, 2)) + list(pts.object)
    y = np.array([round(height-objects[i]['rect'].y1, 4) for i in indices])
    ticks = np.arange(len(y)) < 6
    rows = []
    for method in METHODS:
        k = np.rint(N*transform(pts.ler, method))
        z = np.r_[-np.arange(2, 8), np.log10(transform(k/N, method, True))]
        # Minimise max |s*z + intercept[group] - y| over both groups.
        a = np.column_stack([z, ticks, ~ticks])
        constraint = np.column_stack([np.vstack([a, -a]), -np.ones(2*len(y))])
        fit = linprog([0, 0, 0, 1], constraint, np.r_[y, -y], bounds=(None, None),
                      options={'primal_feasibility_tolerance': 1e-10})
        if not fit.success:
            raise ValueError(fit.message)
        rows.append(dict(method=method, N=N, markers=len(pts), step=fit.x[0],
                         max_error_pt=max(abs(a@fit.x[:3]-y))))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--joint-dir', type=Path, default=DATA.parent/'rl-qec-paired-20261213')
    parser.add_argument('--pdf', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    b = read(DATA, 'fig5b')
    counts(b, args.out)
    write_csv(args.out/'readout.csv', endpoints(read(args.joint_dir, 'joint')))
    if args.pdf:
        write_csv(args.out/'geometry.csv', geometry(args.pdf, b))
