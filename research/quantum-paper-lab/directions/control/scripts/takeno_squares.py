#!/usr/bin/env python3
"""Offline Takeno Figure 3 squares; Python standard library only."""
import argparse
import csv
import json
import math
from pathlib import Path

P = (10, 20, 50, 65, 90, 100, 120, 130, 150)
X = (1136, 1361, 1808, 1979, 2224, 2312, 2476, 2553, 2699)
YS = (1604, 1699, 1831, 1879, 1907, 1921, 1904, 1886, 1857)
YA = (1235, 1119, 914, 790, 695, 599, 509, 478, 377)
TOL = 14*32/1693
NOISE = 10**(-21.7/10)
K = .998*.988**2*.99*.123
Q = math.sin(math.radians(1.5))**2
SHA = '7dd6572c429b8444dc5a0676785eb83248ebd61d0c28c38c2b4f31ee54318b5a'


def add(a, b):
    return [(a[i] if i < len(a) else 0)+(b[i] if i < len(b) else 0)
            for i in range(max(len(a), len(b)))]


def mul(a, b):
    out = [0.]*(len(a)+len(b)-1)
    for i, v in enumerate(a):
        for j, w in enumerate(b):
            out[i+j] += v*w
    return out


def scale(a, s):
    return [v*s for v in a]


def value(a, x):
    v = 0.
    for c in reversed(a):
        v = v*x+c
    return v


def roots(a, lo, hi):
    """All roots on a compact domain, isolated by derivative critical points."""
    a = list(a)
    while len(a) > 1 and a[-1] == 0:
        a.pop()
    if len(a) == 1:
        return []
    if len(a) == 2:
        r = -a[0]/a[1]
        return [r] if lo <= r <= hi else []
    cuts = [lo]+roots([i*a[i] for i in range(1, len(a))], lo, hi)+[hi]
    out = []
    for x in cuts:
        norm = sum(abs(c)*abs(x)**i for i, c in enumerate(a))
        if abs(value(a, x)) <= 1e-13*max(norm, 1e-30):
            out.append(x)
    for left, right in zip(cuts, cuts[1:]):
        if value(a, left)*value(a, right) >= 0:
            continue
        for _ in range(60):
            mid = (left+right)/2
            if value(a, left)*value(a, mid) <= 0:
                right = mid
            else:
                left = mid
        out.append((left+right)/2)
    return sorted(set(out))


def spectrum(x, loss, k):
    b = 2e6*k/(299792458*(.123+loss)/.5)
    s = 1-4*x*K/(.123+loss)/((1+x)**2+b*b)
    a = 1+4*x*K/(.123+loss)/((1-x)**2+b*b)
    return tuple(10*math.log10((v+NOISE)/(1+NOISE))
                 for v in ((1-Q)*s+Q*a, Q*s+(1-Q)*a))


def intersect(a, b):
    return merge([(max(l, u), min(r, v)) for l, r in a for u, v in b
                  if max(l, u) <= min(r, v)])


def merge(parts):
    out = []
    for lo, hi in sorted(parts):
        if out and lo <= out[-1][1]+1e-12:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def allowed(x, loss, k, paper, variable='loss', upper=1.):
    """Invert both branches through rational polynomial band boundaries."""
    if variable == 'loss':
        # Polynomial variable is t=T+L.
        lo, hi = .123, .123+upper
        h2 = (2e6*k*.5/299792458)**2
        ds, da = [h2, 0., (1+x)**2], [h2, 0., (1-x)**2]
        amplitude = [0., 4*x*K]
        evaluate = lambda t: spectrum(x, t-.123, k)
    else:
        lo, hi = 0., .999999
        b2 = (2e6*k*.5/(299792458*(.123+loss)))**2
        ds, da = [1+b2, 2., 1.], [1+b2, -2., 1.]
        amplitude = [0., 4*K/(.123+loss)]
        evaluate = lambda t: spectrum(t, loss, k)
    bands = []
    for j, (u, v) in enumerate(((1-Q, Q), (Q, 1-Q))):
        cuts = [lo, hi]
        numerator = mul(amplitude, add(scale(da, -u), scale(ds, v)))
        denominator = mul(ds, da)
        for sign in (-1, 1):
            d = (1+NOISE)*(10**((paper[j]+sign*TOL)/10)-1)
            cuts.extend(roots(add(numerator, scale(denominator, -d)), lo, hi))
        cuts = sorted(set(cuts))
        ok = lambda z: abs(evaluate(z)[j]-paper[j]) <= TOL+1e-10
        parts = [[a, b] for a, b in zip(cuts, cuts[1:]) if ok((a+b)/2)]
        parts.extend([z, z] for z in cuts if ok(z))
        bands.append(merge(parts))
    shift = .123 if variable == 'loss' else 0.
    return {name: [[a-shift, b-shift] for a, b in parts]
            for name, parts in zip(('s', 'a', 'common'),
                                   (bands[0], bands[1], intersect(*bands)))}


def gain_diagnostic(x, loss, k, paper, power):
    result = allowed(x, loss, k, paper, 'x')
    common = result['common']
    threshold = [[power/b**2, power/a**2 if a else None] for a, b in common]
    return dict(fixed_loss=loss, x_intervals=common,
                gain_intervals=[[1/(1-a)**2, 1/(1-b)**2] for a, b in common],
                threshold_mw_intervals=threshold,
                threshold_180_pm2_sufficient=any(lo <= 182 and (hi is None or hi >= 178)
                                               for lo, hi in threshold))


def run():
    rows, points = [], []
    for p, px, sy, ay in zip(P, X, YS, YA):
        x = math.sqrt(p/180)
        paper = [-10+(1968-y-14)*32/1693 for y in (sy, ay)]
        loss = .00249+.00222*x
        point = dict(power_mw=p, caption_x=x, eps_center_x=(px+14-606)/2308,
                     paper_db=paper, fitted_loss=loss, models={})
        for name, k in (('printed', 1.), ('angular', 2*math.pi)):
            item = dict(low_loss=allowed(x, loss, k, paper, upper=.01),
                        broad_loss=allowed(x, loss, k, paper),
                        conditional_gain=gain_diagnostic(x, loss, k, paper, p))
            conditions = [('Lfit', x, loss)]
            if p == 100:
                conditions += [('measured_L', x, .0038),
                               ('measured_L_gain', 1-1/math.sqrt(18.7), .0038)]
                item['measured_loss_gain_diagnostic'] = gain_diagnostic(x, .0038, k, paper, p)
            for condition, pump, lval in conditions:
                result = spectrum(pump, lval, k)
                for j, branch in enumerate(('s', 'a')):
                    rows.append(dict(power_mw=p, model=name, condition=condition,
                                     branch=branch, x=pump, loss=lval, paper_db=paper[j],
                                     calculated_db=result[j], delta_db=result[j]-paper[j],
                                     tolerance_db=TOL, within=abs(result[j]-paper[j]) <= TOL))
            point['models'][name] = item
        points.append(point)
    summary = {}
    for name in ('printed', 'angular'):
        subset = [r for r in rows if r['model'] == name and r['condition'] == 'Lfit']
        summary[name] = dict(baseline_branches_pass=sum(r['within'] for r in subset),
                            baseline_pairs_pass=sum(all(r['within'] for r in subset
                                                        if r['power_mw'] == p) for p in P),
                            common_loss_low_domain_pairs=sum(bool(p['models'][name]['low_loss']['common']) for p in points),
                            common_loss_broad_domain_pairs=sum(bool(p['models'][name]['broad_loss']['common']) for p in points))
    return dict(source='quant-ph/0702139v1 Figure 3, ppd3.eps lines 2406-2450',
                source_sha256=SHA, diagnostic_only=True, training_steps=0,
                tolerance_db=TOL, horizontal_halfwidth=14/2308,
                numerical_membership_slack_db=1e-10,
                loss_domains=[[0, .01], [0, 1]], summary=summary, points=points), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outdir', required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = run()
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir/'metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2,
                                                     allow_nan=False)+'\n', encoding='utf-8')
    with (args.outdir/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
