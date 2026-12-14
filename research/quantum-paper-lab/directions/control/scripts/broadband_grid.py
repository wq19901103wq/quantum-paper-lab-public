"""Offline standard-library diagnostics for archived broadband teleportation."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1]/'results/broadband-20261214/reference.csv'
SHA = 'e2daa4957a05e408cd9924de1883e600b6f32f380169210b83367c1ab3167ac6'
PUMPS = (.1, .2, .4, .6, 1.)
WIDTH = {5: (5.8, 8.6, 12.4, 15.2, 19.6), 6: (1.2, 2.6, 4.2, 5.2, 6.8)}
T, TOL = .51, .05


def fidelity(fig, e, w):
    a, b = (1+e)**2+w*w, (1-e)**2+w*w
    return 1/(2-4*e/a) if fig == 5 else 1/(1+2*a*b/(a*a+b*b))


def root(fig, e):
    if fig == 5:
        return math.sqrt(4*e/(2-1/T)-(1+e)**2)
    q = 1/T-1
    ratio = q/(1+math.sqrt(1-q*q))
    return math.sqrt((ratio*(1+e)**2-(1-e)**2)/(1-ratio))


def numerical_root(fig, e):
    lo, hi = 0., 1.
    while fidelity(fig, e, hi) >= T:
        hi *= 2
    for _ in range(100):
        mid = (lo+hi)/2
        if fidelity(fig, e, mid) >= T:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def curves():
    if hashlib.sha256(REFERENCE.read_bytes()).hexdigest() != SHA:
        raise ValueError('Reference SHA-256 mismatch')
    groups = {}
    with REFERENCE.open() as stream:
        for row in csv.DictReader(stream):
            fig, e = int(row['figure']), float(row['epsilon'])
            if fig in WIDTH and e:
                x = 12*(float(row['x'])-58.1023)/(391.537-58.1023)-6
                y = .4+.6*(float(row['y'])-77.5353)/(353.031-77.5353)
                groups.setdefault((fig, e), []).append((x, y))
    return groups


def plot_width(points):
    crossings = []
    for (x, f), (y, g) in zip(points, points[1:]):
        if (f >= T) != (g >= T):
            crossings.append(x+(T-f)*(y-x)/(g-f))
    last = max(x for x, f in points if x >= 0 and f >= T)
    return (crossings[-1]-crossings[0], 2*last) if len(crossings) == 2 else (None, None)


def intersect(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    lc = (a[2] if lo == a[0] else True) and (b[2] if lo == b[0] else True)
    uc = (a[3] if hi == a[1] else True) and (b[3] if hi == b[1] else True)
    return (lo, hi, lc, uc) if lo < hi or (lo == hi and lc and uc) else None


def feasible_steps(rows):
    lower = max(r['continuous']/2-(r['paper']+TOL)/2 for r in rows)
    if lower <= 0:
        raise ValueError('Need positive lower bound for finite enumeration')
    feasible = [(lower, max(r['continuous'] for r in rows), False, True)]
    for row in rows:
        r, p = row['continuous']/2, row['paper']
        options = []
        for n in range(1, math.ceil(r/lower)+1):
            v = intersect((r/(n+1), r/n, False, True),
                          ((p-TOL)/(2*n), (p+TOL)/(2*n), True, True))
            if v:
                options.append(v)
        feasible = [v for a in feasible for b in options if (v := intersect(a, b))]
    return dict(strict_lower_bound=lower, intervals=[dict(lower=a, upper=b,
                lower_closed=c, upper_closed=d) for a, b, c, d in sorted(feasible)])


def rounding():
    cases = {}
    for name, df, ds in [('literal_units', .5, .5), ('trailing_zero_tens', 5., 5.)]:
        lo, hi = 2*1.05*(180-df)/(790+ds), 2*1.15*(180+df)/(790-ds)
        cases[name] = dict(lower=lo, upper=hi, overlaps_target=lo <= .565 and hi >= .555)
    return dict(paper=.56, calculated=2*1.1*180/790, delta=2*1.1*180/790-.56,
                tolerance=.005, target=[.555, .565], assumptions=cases,
                required_MHz=.56*790/(2*180))


def evaluate():
    rows, grids = [], []
    for (fig, e), points in sorted(curves().items()):
        p = WIDTH[fig][PUMPS.index(e)]
        full = 2*root(fig, e)
        linear, last = plot_width(points)
        gaps = [b[0]-a[0] for a, b in zip(points, points[1:])]
        grids.append(dict(figure=fig, epsilon=e, vertices=len(points),
                          points=points,
                          threshold_segments=[(a, b) for a, b in zip(points, points[1:])
                                              if (a[1] >= T) != (b[1] >= T)],
                          domain=[points[0][0], points[-1][0]],
                          min_gap=min(gaps), max_gap=max(gaps),
                          zero_distance=min(abs(x) for x, _ in points),
                          max_off_step_01=max(abs(x/.1-round(x/.1))*.1 for x, _ in points)))
        rows.append(dict(figure=fig, epsilon=e, paper=p, continuous=full,
                         continuous_delta=full-p, continuous_pass=abs(full-p) <= TOL,
                         root_check_delta=full-2*numerical_root(fig, e),
                         linear=linear, linear_delta=None if linear is None else linear-p,
                         last_vertex=last, last_vertex_delta=None if last is None else last-p,
                         status='bracketed' if linear is not None else 'outside_plot'))
    return dict(scope='10 bandwidths and Eq.62 only; no paper status reassessment',
                reference_sha256=SHA, threshold=T, tolerance=TOL, rows=rows,
                grids=grids, fixed_steps=feasible_steps(rows), frequency=rounding())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = evaluate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    with (args.output.parent/'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, lineterminator="\n", fieldnames=list(data['rows'][0]))
        writer.writeheader()
        writer.writerows(data['rows'])


if __name__ == '__main__':
    main()
