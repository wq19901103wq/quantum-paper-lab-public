"""Offline whole-circuit mixture, Python 3.9 standard library only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]/'results/colmenarez-fig5-20261213'


def interval(a, b, q, tolerance):
    """All closed solutions; an affine mixture has at most one interval."""
    if tolerance < 0 or not all(math.isfinite(x) for x in (a, b, q, tolerance)):
        raise ValueError('Invalid band')
    if a == b:
        return [[0., 1.]] if abs(a-q) <= tolerance else []
    low, high = sorted(((q-tolerance-a)/(b-a), (q+tolerance-a)/(b-a)))
    low, high = max(0., low), min(1., high)
    return [[low, high]] if low <= high else []


def intersect(rows):
    rows = [r for r in rows if r['readable']]
    empty = [r['key'] for r in rows if not r['intervals']]
    if empty:
        return dict(intervals=[], empty_points=empty)
    low = max((r['intervals'][0][0] for r in rows), default=0.)
    high = min((r['intervals'][0][1] for r in rows), default=1.)
    return dict(intervals=[[low, high]] if low <= high else [], lower=low, upper=high,
                lower_points=[r['key'] for r in rows if r['intervals'][0][0] == low],
                upper_points=[r['key'] for r in rows if r['intervals'][0][1] == high])


def close(a, b):
    if not math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-18):
        raise ValueError('Archived values disagree: %r != %r' % (a, b))


def analyze(source=SOURCE):
    tables = []
    grid = {(d, i) for d in range(3, 12, 2) for i in range(15)}
    for filename, rawname, field in (('comparison.csv', 'metrics.json', 'points'),
                                      ('diagnostic.csv', 'diagnostic.json', 'extra_x')):
        with (source/filename).open(newline='') as f:
            selected = [r for r in csv.DictReader(f) if r['layout'] == 'rotated' and r['scheme'] == 'UEA']
        table = {(int(r['d']), int(r['index'])): r for r in selected}
        if len(selected) != 75 or set(table) != grid:
            raise ValueError('Incomplete or duplicate endpoint grid')
        raw = [r for r in json.loads((source/rawname).read_text())[field]
               if r['layout'] == 'rotated' and r['scheme'] == 'UEA']
        if len(raw) != 75 or {(r['d'], r['index']) for r in raw} != grid:
            raise ValueError('Incomplete raw grid')
        for r in raw:
            saved = table[r['d'], r['index']]
            for key in ('p', 'shots', 'errors', 'pL'):
                close(saved[key], r[key])
            for key, value in zip(('lower95', 'upper95'), r['wilson95']):
                close(saved[key], value)
        tables.append(table)
    rows = []
    for (d, i), a in sorted(tables[0].items()):
        b = tables[1][d, i]
        for key in ('p', 'shots', 'figure', 'half_bar', 'journal', 'limit'):
            if a[key] != b[key]:
                raise ValueError('Endpoint reference mismatch: '+key)
        row = dict(key='d%d:i%d' % (d, i), d=d, index=i, p=float(a['p']), readable=bool(a['figure']))
        for label, r in (('original', a), ('extra_x', b)):
            n, e = int(r['shots']), int(r['errors'])
            if n != (5000000 if i <= 7 else 1000000) or not 0 <= e <= n:
                raise ValueError('Invalid count or budget')
            close(e/n, r['pL'])
            row.update({label: e/n, label+'_shots': n, label+'_errors': e,
                        label+'_lower95': float(r['lower95']), label+'_upper95': float(r['upper95'])})
        if row['readable']:
            q, h = float(a['figure']), float(a['half_bar'])
            limit = 3*math.sqrt(h*h+q*(1-q)/int(a['shots']))+.002*q
            close(limit, a['limit'])
            row.update(figure=q, half_bar=h, journal=float(a['journal']), limit=limit,
                       intervals=interval(row['original'], row['extra_x'], q, limit))
            for label, r in (('original', a), ('extra_x', b)):
                delta = row[label]-q
                close(delta, r['delta'])
                outside = int(abs(delta) > limit)
                if outside != int(r['outside']):
                    raise ValueError('Archived outside flag disagrees')
                row.update({label+'_delta': delta, label+'_outside': outside})
        else:
            row.update(figure=None, half_bar=None, journal=None, limit=None, intervals=None)
        rows.append(row)
    if sum(r['readable'] for r in rows) != 67:
        raise ValueError('Expected 67 readable points')
    total = intersect(rows)
    chosen = total['intervals'][0][0] if total['intervals'] else None
    for row in rows:
        row['illustration_lambda'] = chosen
        if chosen is not None:
            row['mixture'] = (1-chosen)*row['original']+chosen*row['extra_x']
            row['mixture_delta'] = row['mixture']-row['figure'] if row['readable'] else None
            row['mixture_se'] = math.sqrt(sum(w*w*row[k]*(1-row[k])/row[k+'_shots']
                                             for w, k in ((1-chosen, 'original'), (chosen, 'extra_x'))))
            for side in ('lower95', 'upper95'):
                row['mixture_'+side] = (1-chosen)*row['original_'+side]+chosen*row['extra_x_'+side]
    return dict(readable=67, unreadable=8, new_shots=0,
                model='Trial-level circuit choice with branch-specific archived decoder',
                formula='pL(lambda)=(1-lambda)*pL_original+lambda*pL_extra_x',
                tolerance='3*sqrt(h*h+q*(1-q)/N_main)+0.002*q',
                original_rule_model_dependent=False,
                original_rule_comparison='Identical fixed tolerance: q is figure center, not model value.',
                source_sha256={name: hashlib.sha256((source/name).read_bytes()).hexdigest()
                               for name in ('comparison.csv', 'diagnostic.csv', 'metrics.json',
                                            'diagnostic.json', 'protocol.md', 'diagnosis.md')},
                endpoints={k: dict(inside=sum(not r[k+'_outside'] for r in rows if r['readable']),
                                   outside=sum(r[k+'_outside'] for r in rows if r['readable']))
                           for k in ('original', 'extra_x')},
                by_distance={str(d): intersect([r for r in rows if r['d'] == d]) for d in range(3, 12, 2)},
                global_intersection=total, illustration_lambda=chosen,
                uncertainty='Frozen intervals are not confidence intervals. SE assumes independent endpoint samples. Weighted pointwise Wilson endpoints are descriptive, not simultaneous 95% bands. No author-circuit inference.',
                points=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    rows = result['points']
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with args.output.with_name('comparison.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(dict(r, intervals=json.dumps(r['intervals'])) for r in rows)
    print(json.dumps({k: result[k] for k in ('endpoints', 'by_distance', 'global_intersection')}))


if __name__ == '__main__':
    main()
