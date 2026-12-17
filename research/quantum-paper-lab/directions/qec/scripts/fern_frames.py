"""Diagnostic axis-frame scan for Fern and Whaley Table I, p. 2."""
import argparse
import csv
from decimal import Decimal as D, localcontext
import itertools
import json
import math
from pathlib import Path

import fern_dominant as dom

AXES = tuple(itertools.permutations((1, 2, 3)))  # X,Y,Z; component 0 (I) is fixed
TARGET = D(dom.PAPER['5_in_5'][2])
TOL = dom.TOLERANCE
POINTS = tuple((TARGET + d) / 100 for d in (-TOL, D(0), TOL))
GUARD = 1e-15  # empirical margin, not a certified floating-point bound


def framed_rows(p, frames):
    """B syndrome weights 0,1,2; permute only known logical Pauli labels."""
    rows = dom.inner_rows(p, 'B')
    out = []
    for row, perm in zip(rows, frames, strict=True):
        out.append((row[0], *(row[i] for i in perm)))
    return out


def value(p, frames, outer):
    rows = framed_rows(p, frames)
    return dom.information(dom.outer_rows(rows, outer))


def fast_value(p, frames, outer):
    """Double precision prefilter, using the same syndrome convolution and orbit."""
    joint = [tuple(map(float, row)) for row in framed_rows(D(repr(p)), frames)]
    steps = [(61, 2)] + [(4 << j, 2) for j in range(4)]
    if outer == 'F':
        steps = dom.increments('five')
    elif outer == 'P':
        steps = [(1, (x & ~3) | 2) for x, _ in steps]
    terms = []
    for word in itertools.product(range(len(joint)), repeat=5):
        if any(word[j:] + word[:j] < word for j in range(1, 5)):
            continue
        copies = 1 if len(set(word)) == 1 else 5
        a = [float(copies)] + [0.0] * 63
        for label, (dx, dz) in zip(word, steps):
            i, x, y, z = joint[label]
            a = [i*w+x*a[j^dx]+y*a[j^dx^dz]+z*a[j^dz] for j, w in enumerate(a)]
        for j in range(0, 64, 4):
            group = (a[j], a[j+1], a[j+3], a[j+2])
            mass = sum(group)
            terms.extend(w*math.log(2*w/mass) for w in group if w)
    return math.fsum(terms)


def label(frames):
    return '|'.join(''.join('IXYZ'[i] for i in row) for row in frames)


def refine(frames, outer, fa, fb):
    a, _, b = POINTS
    for _ in range(5):
        p = a - fa * (b-a) / (fb-fa)
        fp = value(p, frames, outer)
        if abs(fp) < D('1e-34') and POINTS[0] < p < POINTS[2]:
            return {'root_percent': str(100*p), 'delta_pp': str(100*p-TARGET),
                    'residual_nats': str(fp)}
        a, fa, b, fb = b, fb, p, fp
    raise ArithmeticError('secant failed')


def scan(outer):
    values = {}
    for frames in itertools.product(AXES, repeat=3):
        values[frames] = tuple(fast_value(float(p), frames, outer) for p in POINTS)
    best = min(abs(mid) for _, mid, _ in values.values())
    hits, near = [], []
    screened = 0
    for frames, (lo, mid, hi) in values.items():
        candidate = min(lo, hi) <= GUARD and max(lo, hi) >= -GUARD
        close = abs(mid) <= best + GUARD
        if not (candidate or close):
            continue
        screened += candidate
        left, right = (value(p, frames, outer) for p in POINTS[::2])
        item = dict(frames=label(frames), lower_nats=str(left), upper_nats=str(right))
        if close:
            near.append(dict(item, midpoint_nats=str(value(POINTS[1], frames, outer))))
        if left > 0 > right:
            hits.append(item)
            if len(hits) == 1:
                item.update(refine(frames, outer, left, right))
    return dict(tested=len(values), screened=screened, compatible=len(hits), hits=hits,
                midpoint_rechecked=len(near),
                nearest_midpoint=min(near, key=lambda x: abs(D(x['midpoint_nats']))))


def calculate():
    with localcontext() as ctx:
        ctx.prec = 52
        scans = {outer: scan(outer) for outer in 'BPF'}
    return dict(paper='arXiv:0708.1597v3 Table I p. 2', diagnostic_only=True,
                inner='B', axes='XYZ', target_percent=str(TARGET), tolerance_pp=str(TOL),
                points_percent=[str(p*100) for p in POINTS], guard_nats=GUARD,
                tested=sum(s['tested'] for s in scans.values()), scan=scans)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    out = ap.parse_args().output
    data = calculate()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    with out.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['outer', 'frames', 'paper_percent', 'criterion', 'lower_nats',
                    'upper_nats', 'midpoint_nats', 'root_percent', 'delta_pp'])
        for outer, result in data['scan'].items():
            for row in result['hits'] + [result['nearest_midpoint']]:
                kind = 'nearest midpoint' if 'midpoint_nats' in row else 'bracket'
                w.writerow([outer, row['frames'], TARGET, kind, row['lower_nats'],
                            row['upper_nats'], row.get('midpoint_nats', ''),
                            row.get('root_percent', ''), row.get('delta_pp', '')])


if __name__ == '__main__':
    main()
