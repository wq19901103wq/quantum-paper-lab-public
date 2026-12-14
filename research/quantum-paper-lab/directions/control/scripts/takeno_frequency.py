#!/usr/bin/env python3
"""Offline Figure 3 frequency diagnostic; Python 3.9 standard library only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / 'results/takeno-opo-20261214/vertices.csv'
DIGEST = 'd1f43e4e63f7df248ee22c7dbce87a5138058631571d3577efae0e021867dda3'
CIRCUIT = 10**(-21.7/10)
TOLERANCE = 2.5*32/(1968-275)
ROOT_ERROR = 1e-10


def load_points():
    data = REFERENCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('unexpected vertices.csv version')
    points = []
    for r in csv.DictReader(data.decode('ascii').splitlines()):
        if r['series'] not in ('1.5_s', '1.5_a', '3.9_s', '3.9_a'):
            continue
        x = (float(r['eps_x'])-606)/(2914-606)
        loss = .00249+.00222*x
        q = math.sin(math.radians(float(r['series'].split('_')[0])))**2
        u, v = (1-q, q) if r['series'].endswith('_s') else (q, 1-q)
        points.append(dict(series=r['series'], line=int(r['line']), x=x,
                           paper=-10+(1968-float(r['eps_y']))*32/(1968-275),
                           p=(1+x)**2, m=(1-x)**2, u=u, v=v,
                           amplitude=4*x*.998*.988**2*.99*.123/(.123+loss),
                           scale=2e6/(299792458*(.123+loss)/.5)))
    if len(points) != 588:
        raise ValueError('expected all 588 Figure 3 vertices')
    return points


def spectrum(r, k, noise):
    if r['amplitude'] == 0:
        return 0.
    z = (r['scale']*k)**2
    if r['m']+z == 0:
        return math.inf  # threshold, zero frequency: both mixed branches diverge
    variance = 1+r['amplitude']*(-r['u']/(r['p']+z)+r['v']/(r['m']+z))
    return 10*math.log10((variance+noise)/(1+noise))


def roots(a, b, c):
    """All real roots, including linear and repeated-root cases."""
    if a == 0:
        return [] if b == 0 else [-c/b]
    disc = b*b-4*a*c
    if disc < 0:
        return []
    q = -.5*(b+math.copysign(math.sqrt(disc), b))
    return [-b/(2*a)] if q == 0 else sorted(set((q/a, c/q)))


def point_intervals(r, noise):
    """Invert both band edges in z=(2kf/gamma)^2; retain every component."""
    if r['amplitude'] == 0:
        return [(0., math.inf)] if abs(r['paper']) <= TOLERANCE else []
    cuts = [0.]
    for sign in (-1, 1):
        d = (1+noise)*(10**((r['paper']+sign*TOLERANCE)/10)-1)
        a, p, m, u, v = (r[key] for key in ('amplitude', 'p', 'm', 'u', 'v'))
        for z in roots(d, d*(p+m)-a*(v-u), d*p*m-a*(v*p-u*m)):
            if z >= 0 and m+z > 0:
                cuts.append(math.sqrt(z)/r['scale'])
    cuts = sorted(set(cuts))
    intervals = []
    for lo, hi in zip(cuts, cuts[1:]+[math.inf]):
        mid = (lo+hi)/2 if math.isfinite(hi) else lo+max(1., lo)
        if abs(spectrum(r, mid, noise)-r['paper']) <= TOLERANCE:
            intervals.append((lo, hi))
    # Retain isolated tangencies too. Numerical slack is only for root membership.
    for k in cuts:
        if abs(spectrum(r, k, noise)-r['paper']) <= TOLERANCE+1e-11:
            if not any(lo <= k <= hi for lo, hi in intervals):
                intervals.append((k, k))
    return sorted(intervals)


def intersect(left, right):
    values = sorted((max(a, c), min(b, d)) for a, b in left for c, d in right
                    if max(a, c) <= min(b, d))
    merged = []
    for lo, hi in values:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
        else:
            merged.append((lo, hi))
    return merged


def comparisons(points, k, noise, condition):
    return [dict(condition=condition, k=k, series=r['series'], line=r['line'], x=r['x'],
                 paper=r['paper'], calculated=spectrum(r, k, noise),
                 delta=spectrum(r, k, noise)-r['paper'], tolerance=TOLERANCE,
                 within=abs(spectrum(r, k, noise)-r['paper']) <= TOLERANCE)
            for r in points]


def summarize(rows):
    return dict(count=len(rows), within=sum(r['within'] for r in rows),
                worst=max(rows, key=lambda r: abs(r['delta'])))


def solve(points, noise):
    common = [(0., math.inf)]
    allowed_points = []
    for r in points:
        allowed = point_intervals(r, noise)
        allowed_points.append(allowed)
        common = intersect(common, allowed)
    conflict = []
    if not common:
        for i, allowed in enumerate(allowed_points):
            for j in range(i):
                if not intersect(allowed, allowed_points[j]):
                    conflict = [dict(series=points[n]['series'], line=points[n]['line'],
                                     intervals=allowed_points[n]) for n in (j, i)]
                    break
            if conflict:
                break
    boundaries = []
    for lo, hi in common:
        for side, k, outside in (('lower', lo, lo-1e-7), ('upper', hi, hi+1e-7)):
            if not math.isfinite(k):
                continue
            rows = comparisons(points, k, noise, side)
            active = min(rows, key=lambda r: abs(abs(r['delta'])-TOLERANCE))
            vertex = next(r for r in points if r['line'] == active['line'])
            target = vertex['paper']+math.copysign(TOLERANCE, active['delta'])
            left, right = max(0., k-1e-7), k+1e-7
            residual = lambda value: spectrum(vertex, value, noise)-target
            if residual(left)*residual(right) > 0:
                raise ValueError('boundary is not bracketed')
            while right-left > ROOT_ERROR/100:
                mid = (left+right)/2
                if residual(left)*residual(mid) <= 0:
                    right = mid
                else:
                    left = mid
            boundaries.append(dict(side=side, k=k, limiting_vertex=active,
                                   independent_bisection_bracket=[left, right],
                                   max_excess_db=max(abs(r['delta'])-TOLERANCE for r in rows),
                                   inside=summarize(comparisons(points, k+(1e-7 if side == 'lower' else -1e-7), noise, side)),
                                   outside=summarize(comparisons(points, max(0., outside), noise, side))))
    return dict(intervals=common, contains_1=any(a <= 1 <= b for a, b in common),
                contains_2pi=any(a <= 2*math.pi <= b for a, b in common),
                max_point_components=max(map(len, allowed_points)),
                empty_intersection_witness=conflict, boundaries=boundaries)


def run():
    points = load_points()
    rows, modes = [], {}
    for name, noise in (('circuit', CIRCUIT), ('no_circuit', 0.)):
        result = solve(points, noise)
        result['original_conditions'] = {}
        for label, k in (('printed', 1.), ('angular', 2*math.pi)):
            part = comparisons(points, k, noise, name+'/'+label)
            rows.extend(part)
            result['original_conditions'][label] = summarize(part)
        for i, (lo, hi) in enumerate(result['intervals']):
            rows.extend(comparisons(points, (lo+hi)/2, noise, name+'/interval_'+str(i)))
        for boundary in result['boundaries']:
            rows.extend(comparisons(points, boundary['k'], noise, name+'/'+boundary['side']))
        modes[name] = result
    return dict(source='quant-ph/0702139v1, ppd3.eps via archived vertices.csv',
                input_sha256=DIGEST, points=len(points), training_steps=0,
                fixed_parameters=dict(theta_degrees=[1.5, 3.9], T=.123, eta=.998,
                                      xi=.988, zeta=.99, length_m=.5, frequency_hz=1e6,
                                      c_m_s=299792458, loss='0.00249+0.00222*x'),
                diagnostic_only=True, tolerance_db=TOLERANCE,
                numerical_k_absolute_tolerance=ROOT_ERROR, modes=modes), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', encoding='utf-8', newline='\n') as stream:
        json.dump(metrics, stream, indent=2, allow_nan=False)
        stream.write('\n')
    with args.output.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
