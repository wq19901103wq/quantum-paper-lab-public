"""Feasible constant-prior polygon for AlphaQubit Extended Data Fig. 2a."""
import argparse
import csv
import json
from fractions import Fraction
from math import erf, exp, pi, sqrt
from pathlib import Path

REFERENCE = (Path(__file__).resolve().parents[1] /
             'results/alpha-readout-20261215/reference.csv')
SNR, T = 10., .01
PROB_TOL = .408/2 / (65.368733*.998785)
TOLERANCES = (PROB_TOL, 2*PROB_TOL, PROB_TOL)
CAPTION = (.4975, .4975, .005)
CANDIDATES = ('0.005', '0.001', '0.001348')


def gaussian(x):
    return sqrt(SNR/pi)*exp(-SNR*x*x)


def density(z, state):
    """Methods closed form for the three conditional readout densities."""
    if state == 0:
        return gaussian(z)
    x, t = z-(state-1), state*T
    u = x-t/(2*SNR)
    decay = .5*t*exp(-t*(x-t/(4*SNR)))*(
        erf(sqrt(SNR)*u)+erf(sqrt(SNR)*(1-u)))
    return decay + exp(-t)*gaussian(x-1)


def clip(poly, line):
    """Clip a convex polygon in (w0,w1) by A*w0+B*w1+C >= 0, exactly."""
    A, B, C = line
    if not poly:
        return []
    out = []
    for i, p in enumerate(poly):
        q = poly[(i+1) % len(poly)]
        fp = A*p[0]+B*p[1]+C
        fq = A*q[0]+B*q[1]+C
        inp, inq = fp >= 0, fq >= 0
        if inp and inq:
            out.append(q)
        elif inp != inq:
            if fp == fq:
                raise ValueError('Degenerate intersection')
            t = fp/(fp-fq)
            cross = (p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1]))
            if inp:
                out.append(cross)
            else:
                out.append(cross)
                out.append(q)
    clean = []
    for v in out:
        if not clean or v != clean[-1]:
            clean.append(v)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    return clean


def halfplane(a):
    """Convert sum_i a_i*w_i >= 0 to (A,B,C) on w2 = 1-w0-w1."""
    return (a[0]-a[2], a[1]-a[2], a[2])


def constraints(rows, dens):
    """Build all exact linear half-planes for the 1035 posterior points."""
    lines = []
    for row in rows:
        s, p = row['state'], Fraction(row['paper'])
        t = Fraction(row['tolerance'])
        P = dens[row['z']]
        hi, lo = [], []
        for i in range(3):
            hi.append(((p+t-1) if i == s else (p+t))*P[i])
            lo.append(((1-p+t) if i == s else -(p-t))*P[i])
        for a in (hi, lo):
            A, B, C = halfplane(a)
            lines.append((A, B, C))
    return lines


def feasible_polygon(lines):
    poly = [(Fraction(0), Fraction(0)), (Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(1))]
    for line in lines:
        poly = clip(poly, line)
        if not poly:
            break
    return poly


def coords(poly):
    return [(x, y, 1-x-y) for x, y in poly]


def interval(values):
    return [float(min(values)), float(max(values))]


def evaluate(rows, dens, weights):
    """Exact pass test and floating differences for a fixed prior."""
    w = [Fraction(x) for x in weights]
    passed = 0
    worst = 0.
    by_state = {}
    values = []
    for row in rows:
        s, p = row['state'], Fraction(row['paper'])
        t = Fraction(row['tolerance'])
        P = dens[row['z']]
        S = sum(w[i]*P[i] for i in range(3))
        diff_exact = w[s]*P[s]/S - p
        diff = float(diff_exact)
        ok = abs(diff_exact) <= t
        passed += ok
        worst = max(worst, abs(diff))
        entry = by_state.setdefault(str(s), dict(n=0, passed=0, max_abs_error=0.))
        entry['n'] += 1
        entry['passed'] += ok
        entry['max_abs_error'] = max(entry['max_abs_error'], abs(diff))
        values.append((float(w[s]*P[s]/S), diff, bool(ok)))
    return dict(weights=[float(x) for x in weights], n=len(rows), passed=passed,
                max_abs_error=worst, by_state=by_state), values


def simulate():
    with REFERENCE.open(encoding='utf-8') as src:
        all_rows = list(csv.DictReader(src))
    post = [r for r in all_rows if r['quantity'] == 'posterior']
    if len(post) != 1035:
        raise ValueError('Expected 1035 posterior rows')
    counts = {}
    for r in post:
        counts[r['state']] = counts.get(r['state'], 0) + 1
    if counts != {'0': 345, '1': 345, '2': 345}:
        raise ValueError('Unexpected posterior state counts')
    zvals = {}
    for r in post:
        z = float(r['z'])
        r['z'] = z
        r['state'] = int(r['state'])
        r['paper'] = float(r['paper'])
        r['tolerance'] = TOLERANCES[r['state']]
        zvals[z] = None
    if len(zvals) != 345:
        raise ValueError('Expected 345 distinct z values')
    dens = {}
    for z in zvals:
        pf = tuple(Fraction(density(z, s)) for s in range(3))
        if min(pf) <= 0:
            raise ValueError('Non-positive density')
        dens[z] = pf

    caption, caption_values = evaluate(post, dens, CAPTION)
    lines = constraints(post, dens)
    poly = feasible_polygon(lines)
    xyz = coords(poly)
    if xyz:
        proj = {f'w{i}': interval([v[i] for v in xyz]) for i in range(3)}
        proj_exact = {f'w{i}': (min(v[i] for v in xyz),
                                max(v[i] for v in xyz)) for i in range(3)}
    else:
        proj, proj_exact = {}, {}
    candidates = {}
    for text in CANDIDATES:
        v = Fraction(text)
        candidates[text] = dict(
            w2=float(text),
            exists=bool(xyz) and proj_exact['w2'][0] <= v <= proj_exact['w2'][1])
    symmetric = {}
    for text in CANDIDATES:
        v = Fraction(text)
        w = ((1-v)/2, (1-v)/2, v)
        result, values = evaluate(post, dens, w)
        result['passes_all'] = result['passed'] == result['n']
        symmetric[text] = result
        if text == '0.001':
            diag_001 = values
        elif text == '0.001348':
            diag_001348 = values

    metrics = dict(
        figure='Extended Data Fig. 2a lower panel',
        model=dict(snr=SNR, t=T, sigma=1/sqrt(2*SNR), density='Methods closed form',
                   rows=len(post), z_values=len(zvals),
                   tolerance=dict(base=PROB_TOL, by_state=list(TOLERANCES))),
        caption_prior=caption,
        feasible_region=dict(
            constraints=len(lines), nonempty=bool(xyz),
            vertices=len(poly), weights=[list(map(float, v)) for v in xyz],
            projection=proj,
            w2_candidates=candidates),
        symmetric_diagnostics=symmetric,
        diagnostic_only=True, paper_reproduced=False)

    return metrics, post, caption_values, diag_001, diag_001348


def write_outputs(output, metrics, rows, caption, d1, d1348):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n',
                      encoding='utf-8')
    fields = ['quantity', 'state', 'z', 'paper', 'tolerance',
              'caption_prediction', 'caption_difference', 'caption_passed',
              'symmetric_0001_prediction', 'symmetric_0001_passed',
              'symmetric_001348_prediction', 'symmetric_001348_passed']
    with output.with_name('comparison.csv').open('w', encoding='utf-8',
                                                newline='') as dst:
        writer = csv.DictWriter(dst, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        for row, c, a, b in zip(rows, caption, d1, d1348):
            writer.writerow({
                'quantity': 'posterior', 'state': row['state'], 'z': row['z'],
                'paper': row['paper'], 'tolerance': row['tolerance'],
                'caption_prediction': c[0], 'caption_difference': c[1],
                'caption_passed': c[2],
                'symmetric_0001_prediction': a[0],
                'symmetric_0001_passed': a[2],
                'symmetric_001348_prediction': b[0],
                'symmetric_001348_passed': b[2]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output
    metrics, rows, caption, d1, d1348 = simulate()
    write_outputs(out, metrics, rows, caption, d1, d1348)
    print(json.dumps(metrics['feasible_region'], ensure_ascii=False))
    print(metrics['caption_prior']['passed'], metrics['caption_prior']['max_abs_error'])


if __name__ == '__main__':
    main()
