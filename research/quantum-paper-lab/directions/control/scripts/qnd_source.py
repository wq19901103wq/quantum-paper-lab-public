"""Kimble et al. Fig. 4. Archive comparison and quadratic lower bound."""
import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

from qnd_optics import fig4_curve

ROOT = Path(__file__).resolve().parents[1] / 'results'
SOURCE = ROOT / 'qnd-source-20261216/source.csv'
OLD = ROOT / 'qnd-optics-20261215/reference.csv'
COUNTS = dict(SQL=25, conv=49, si=49, vo=37, sv=37, fixed=117)
# LP used only to locate the extremal rows. Recheck the bounds without a solver.
SUPPORT = dict(old_sample=(4745, 4759, 4769, 4862), all=(4744, 4757, 4769, 4862),
               inside_frame=(4744, 4757, 4769, 4861))


def k(x):
    return 2/(x*x*(1+x*x))


def bounds(points, radius):
    """Enclose absolute divided-difference sums of D for each sign.

    K and D=4*y^2/(1+x^2) decrease with x. Keep the axis calibration fixed.
    Rational arithmetic after mapping log coordinates to floats.
    """
    fx = Fraction(10**(2*radius/(455.624-216.8252)))
    fy = Fraction(10**(2*radius/(487.9536-363.9834)))
    boxes = []
    for x, y in points:
        xl, xh = Fraction(x)/fx, Fraction(x)*fx
        yl, yh = Fraction(y)/fy, Fraction(y)*fy
        boxes.append((k(xh), k(xl), 4*yl**2/(1+xh**2), 4*yh**2/(1+xl**2)))
    sums = [[0, 0], [0, 0]]
    for i, (a, b, lo, hi) in enumerate(boxes):
        for j, (c, d, _, _) in enumerate(boxes):
            if i == j:
                continue
            lower, upper = (a-d, b-c) if i < j else (c-b, d-a)
            if lower <= 0:
                raise ValueError('Overlapping K intervals')
            lo /= upper
            hi /= lower
        sums[i % 2][0] += lo
        sums[i % 2][1] += hi
    return sums


def certificate(rows, lines):
    points = [rows[n] for n in lines]
    pos, neg = bounds(points, 0)
    larger = int(neg[0] > pos[0])
    intervals = bounds(points, .0005)
    big, small = intervals[larger][0], intervals[1-larger][1]
    ratio = math.sqrt(max(1, float(big/small)))
    r = math.sqrt(float(max(pos[0], neg[0])/min(pos[0], neg[0])))
    e = (r-1)/(r+1)
    # Interpolate the alternation values on three rows to get a primal witness.
    t = [k(x) for x, y in points]
    a = b = c = 0.
    for i, (x, y) in enumerate(points[:3]):
        u, v = t[(i+1)%3], t[(i+2)%3]
        w = 4*y*y/(1+x*x)*(1-e if i%2 == larger else 1+e)**2/((t[i]-u)*(t[i]-v))
        a, b, c = a+w, b-w*(u+v), c+w*u*v
    errors = []
    for n, (x, y) in rows.items():
        if n > max(lines):
            continue
        value = math.sqrt(((a*k(x)+b)*k(x)+c)/(2*k(x)*x*x))
        errors.append(abs(value/y-1))
    return dict(lines=lines, positive=float(pos[0]), negative=float(neg[0]),
                lower=e, lower_with_rounding=(ratio-1)/(ratio+1),
                excludes_3pct_with_rounding=big*97**2 > small*103**2,
                coefficients=[a,b,c], checked=len(errors), upper=max(errors))


def band(group, mode):
    """Fig. 4 log-linear paths vs SQL, and exact roots of K+1/K=target."""
    pairs = sorted((x, x*y) for x, y, g in group.values())
    intervals = [(x, u, y, v) for (x, u), (y, v) in zip(pairs, pairs[1:])
                 if (u < 1) != (v < 1)]
    if len(intervals) != 2 or pairs[0][1] <= 1 or pairs[-1][1] <= 1:
        raise ValueError('Expected one sub-SQL interval')

    def read(x):
        for (a, u), (b, v) in zip(pairs, pairs[1:]):
            if a <= x <= b:
                return u*(v/u)**(math.log(x/a)/math.log(b/a))
        raise ValueError('Outside the source path')

    s = .1
    target = 2/s if mode == 'si' else 2*(2-s+1/s)/(s+1/s)
    high_k = (target+math.sqrt(target**2-4))/2
    edges = []
    for (a, u, b, v), coupling in zip(intervals, (high_k, 1/high_k)):
        digitized = a*(b/a)**(-math.log(u)/math.log(v/u))
        x = math.sqrt(4/coupling/(1+math.sqrt(1+8/coupling)))
        ratio = x*fig4_curve(x, mode)
        edges.append(dict(bracket=[a,b], digitized=digitized, predicted=x,
                          delta=x-digitized, bracketed=a <= x <= b,
                          relative_amplitude_error=ratio/read(x)-1))
    width = {key: edges[1][key]-edges[0][key] for key in ('digitized','predicted')}
    return dict(edges=edges, width=width, gamma_figure=read(1.),
                gamma_formula=fig4_curve(1., mode), gamma_printed=.32)


def run(output):
    with SOURCE.open(encoding='utf-8') as f:
        data = list(csv.DictReader(f))
    with OLD.open(encoding='utf-8') as f:
        old = [r for r in csv.DictReader(f) if r['figure'] == '4']
    if len(data) != sum(COUNTS.values()) or len(old) != 296:
        raise ValueError('Unexpected figure size')
    curves, comparison, fixed, bands = {}, [], {}, {}
    for mode, count in COUNTS.items():
        group = {int(r['eps_line']): (float(r['x']), float(r['paper']), float(r['gwinc']))
                 for r in data if r['curve'] == mode}
        if len(group) != count:
            raise ValueError(mode)
        if mode in ('fixed','si'):
            bands[mode] = band(group, mode)
        matched = {}
        for row in old:
            if row['curve'] != mode:
                continue
            x, y = float(row['x']), float(row['paper'])
            n = min(group, key=lambda i: abs(group[i][0]-x))
            if n in matched:
                raise ValueError('Ambiguous match')
            matched[n] = (x, y)
        errors, cross, shifts = {}, [], []
        for n, (x, y, g) in group.items():
            z = 1/x if mode == 'SQL' else fig4_curve(x, mode)
            cross.append(abs(g/z-1))
            errors[n] = abs(z/y-1)
            if n in matched:
                xx, yy = matched[n]
                shifts.append((abs(xx/x-1), abs(yy/y-1)))
            if mode == 'fixed':
                fixed[n] = x, y
            comparison.append((mode, n, x, y, z, z-y, z/y-1, g, g/y-1,
                               int(errors[n] <= .03), int(n in matched)))
        if not max(cross) <= 1e-9:
            raise ValueError('GWINC disagreement')
        curves[mode] = dict(vertices=count, passed=sum(v <= .03 for v in errors.values()),
                            worst_line=max(errors, key=errors.get), max_relative=max(errors.values()),
                            max_gwinc_relative=max(cross), old_count=len(matched),
                            max_pdf_dx=max(u for u,v in shifts), max_pdf_dy=max(v for u,v in shifts),
                            extra_lines=sorted(group.keys()-matched.keys()))
    ratios = {key: bands['fixed']['width'][key]/bands['si']['width'][key]
              for key in ('digitized', 'predicted')}
    result = dict(curves=curves, sub_sql=bands, width_ratios=ratios,
                  certificates={s: certificate(fixed, lines)
                                              for s, lines in SUPPORT.items()})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with output.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('curve eps_line x paper formula delta relative gwinc gwinc_relative passed sampled'.split())
        w.writerows(comparison)
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    run(ap.parse_args().output)
