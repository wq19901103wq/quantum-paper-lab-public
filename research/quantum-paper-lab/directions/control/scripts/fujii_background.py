"""Fig.14 background coefficient diagnosis; Python 3.11 standard library."""
import argparse
import ast
import csv
import hashlib
import json
import math
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'results/fujii-esn-20261215'
SIZES = (10, 20, 30, 50, 100, 200, 300, 500)


def npy(data):
    """Decode numeric C-order NPY only; never evaluate code or unpickle."""
    if data[:6] != b'\x93NUMPY' or data[6:8] not in (b'\x01\x00', b'\x02\x00'):
        raise ValueError('NPY version')
    width = 2 if data[6] == 1 else 4
    n = int.from_bytes(data[8:8+width], 'little')
    end = 8 + width + n
    h = ast.literal_eval(data[8+width:end].decode('latin1'))
    d, shape = h['descr'], h['shape']
    if h['fortran_order'] or not isinstance(shape, tuple) or any(type(v) is not int or v < 0 for v in shape):
        raise ValueError('NPY layout')
    formats = {'<f8': 'd', '<i8': 'q', '<f4': 'f', '<i4': 'i'}
    if d not in formats:
        raise ValueError('numeric little-endian NPY required')
    fmt = formats[d]
    if len(data)-end != math.prod(shape)*struct.calcsize(fmt):
        raise ValueError('NPY size')
    values = [v[0] for v in struct.iter_unpack('<'+fmt, data[end:])]
    if not all(math.isfinite(v) for v in values):
        raise ValueError('nonfinite NPY')
    return shape, values


def load(path):
    with zipfile.ZipFile(path) as z:
        shape, values = npy(z.read('capacities.npy'))
    if shape != (8, 100, 2, 40, 7):
        raise ValueError('trial shape')
    return values


def polynomial(samples, original, ref, sd, margin):
    n = len(samples)
    raw = [x + original*b for x, b in samples]
    bg = [b for x, b in samples]
    a, b = math.fsum(raw)/n, math.fsum(bg)/n
    va = math.fsum((x-a)**2 for x in raw)/(n-1)
    vb = math.fsum((x-b)**2 for x in bg)/(n-1)
    cov = math.fsum((x-a)*(y-b) for x, y in zip(raw, bg))/(n-1)
    return (a, b, va, cov, vb, ref, sd, margin)


def observe(p, c):
    a, b, va, cov, vb, ref, sd, margin = p
    mu = a-b*c
    sigma = math.sqrt(max(0., va-2*cov*c+vb*c*c))
    delta = mu-ref
    tol = .3*math.hypot(sigma, sd)+margin
    return mu, sigma, delta, tol, abs(delta) <= tol+1e-10


def roots(a, b, c):
    if abs(a) < 1e-18:
        return [] if abs(b) < 1e-18 else [-c/b]
    disc = b*b-4*a*c
    if disc < 0:
        return []
    s = math.sqrt(disc)
    q = -.5*(b+math.copysign(s, b))
    return [-b/(2*a)] if q == 0 else [q/a, c/q]


def intervals(p):
    a, b, va, cov, vb, ref, sd, margin = p
    d = a-ref
    cuts = [0., 501.]
    for sign in (-1, 1):
        e = d-sign*margin
        cuts.extend(x for x in roots(b*b-.09*vb, -2*e*b+.18*cov,
                                    e*e-.09*(va+sd*sd)) if 0 < x < 501)
    cuts = sorted(set(cuts))
    pieces = [(x, x) for x in cuts if observe(p, x)[-1]]
    pieces += [(l, r) for l, r in zip(cuts, cuts[1:]) if observe(p, (l+r)/2)[-1]]
    out = []
    for l, r in sorted(pieces):
        if out and l <= out[-1][1]+1e-9:
            out[-1][1] = max(out[-1][1], r)
        else:
            out.append([l, r])
    return out


def contains(interval, c):
    return any(l-1e-9 <= c <= r+1e-9 for l, r in interval)


def candidates(groups):
    cuts = sorted({0., 501., *(x for g in groups for pair in g for x in pair)})
    return sorted(set(cuts + [(a+b)/2 for a, b in zip(cuts, cuts[1:])]))


def sweep(groups):
    # Closed intervals: process starts before scoring and ends after scoring.
    events = {}
    for g in groups:
        for l, r in g:
            events.setdefault(l, [0, 0])[0] += 1
            events.setdefault(r, [0, 0])[1] += 1
    count, best, chosen = 0, 0, 0.
    for c, (starts, ends) in sorted(events.items()):
        count += starts
        if count > best:
            best, chosen = count, c
        count -= ends
    return {'passed': best, 'c': chosen}


def intersect(a, b):
    return [[max(l, x), min(r, y)] for l, r in a for x, y in b
            if max(l, x) <= min(r, y)]


def optimize(pairs):
    joint = [intersect(a, b) for a, b in pairs]
    common = sweep(joint)
    best = {'passed': 0, 'stm_c': 0., 'pc_c': 0.}
    for c in candidates([a for a, b in pairs]):
        active = [b for a, b in pairs if contains(a, c)]
        result = sweep(active)
        if result['passed'] > best['passed']:
            best = dict(passed=result['passed'], stm_c=c, pc_c=result['c'])
    return common, best


def summary(polys, cs):
    obs = [[observe(p, c) for p, c in zip(pair, cs)] for pair in polys]
    result = {'both': sum(all(x[-1] for x in row) for row in obs)}
    for j, axis in enumerate(('stm', 'pc')):
        ds = [row[j][2] for row in obs]
        es = [row[j][1]-pair[j][6] for row, pair in zip(obs, polys)]
        result[axis] = dict(passed=sum(row[j][-1] for row in obs),
                           mean_delta=math.fsum(ds)/len(ds),
                           rmse=math.sqrt(math.fsum(x*x for x in ds)/len(ds)),
                           sd_rmse=math.sqrt(math.fsum(x*x for x in es)/len(es)))
    return result


def run(output, source=ROOT):
    values = load(source/'trials.npz')
    with (source/'comparison.csv').open(encoding='utf-8', newline='') as f:
        refs = list(csv.DictReader(f))
    if len(refs) != 640:
        raise ValueError('reference count')
    results, rows = {}, []
    for rule in ('A', 'B'):
        polys, feasible = [], []
        for ref in refs:
            i, c, k = SIZES.index(int(ref['size'])), ('I', 'II').index(ref['case']), int(ref['point'])-1
            pair = []
            for axis, field, bg, count in (('stm', 0, 4, 501), ('pc', 1 if rule == 'A' else 2, 5, 501 if rule == 'A' else 500)):
                samples = []
                for t in range(100):
                    pos = ((((i*100+t)*2+c)*40+k)*7)
                    samples.append((values[pos+field], values[pos+bg]))
                p = polynomial(samples, count, float(ref['paper_'+axis]),
                               float(ref['paper_'+axis+'_sd']), .02 if axis == 'stm' else .005)
                # Verify archived moments before scanning.
                name = axis if field != 2 else 'pc_without_zero'
                o = observe(p, count)
                if abs(o[0]-float(ref[name])) > 1e-9 or abs(o[1]-float(ref[name+'_sd'])) > 1e-8:
                    raise ValueError('archived moment mismatch')
                pair.append(p)
            polys.append(pair)
            feasible.append([intervals(p) for p in pair])
        common, separate = optimize(feasible)
        original = (501, 501 if rule == 'A' else 500)
        checks = {'original': original, 'zero': (0, 0), 'one': (1, 1),
                  'common_best': (common['c'], common['c']),
                  'separate_best': (separate['stm_c'], separate['pc_c'])}
        if summary(polys, checks['common_best'])['both'] != common['passed'] or summary(polys, checks['separate_best'])['both'] != separate['passed']:
            raise ValueError('interval sweep mismatch')
        results[rule] = dict(common=common, separate=separate,
                            axis_maxima={axis: sweep([pair[j] for pair in feasible])
                                         for j, axis in enumerate(('stm', 'pc'))},
                            full_common_interval=intersect_all([intersect(a,b) for a,b in feasible]),
                            checks={name: summary(polys, cs) for name, cs in checks.items()})
        for ref, pair, ints in zip(refs, polys, feasible):
            row = {key: ref[key] for key in ('case', 'size', 'point', 'assumed_radius')}
            row['rule'] = rule
            for axis, p, interval in zip(('stm', 'pc'), pair, ints):
                row[axis+'_intervals'] = json.dumps(interval, separators=(',', ':'))
                row['paper_'+axis], row['paper_'+axis+'_sd'] = p[5:7]
                for name, cs in checks.items():
                    j = 0 if axis == 'stm' else 1
                    mu, sd, delta, tol, passed = observe(p, cs[j])
                    for key, value in dict(c=cs[j], mean=mu, sd=sd, delta=delta,
                                           sd_delta=sd-p[6], tolerance=tol, passed=passed).items():
                        row[axis+'_'+name+'_'+key] = value
            rows.append(row)
    expected = {'A': (606, 1, 0), 'B': (606, 632, 604)}
    for rule, counts in expected.items():
        r = results[rule]['checks']['original']
        if (r['stm']['passed'], r['pc']['passed'], r['both']) != counts:
            raise ValueError('original regression')
    result = dict(figure=14, points=640, sample_count=100, range=[0,501],
                  reproduced=False, rules=results,
                  sha256={name: hashlib.sha256((source/name).read_bytes()).hexdigest()
                          for name in ('trials.npz', 'comparison.csv')})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with output.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return result


def intersect_all(groups):
    out = [[0., 501.]]
    for g in groups:
        out = intersect(out, g)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', required=True, type=Path)
    args = ap.parse_args()
    result = run(args.output)
    print(json.dumps(result['rules'], ensure_ascii=False, indent=2))
