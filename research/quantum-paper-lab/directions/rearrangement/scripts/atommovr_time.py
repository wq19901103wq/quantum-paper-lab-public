"""Offline Fig. 5e conditional mean curve comparison (standard library)."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SOURCES = [Path('results/atommovr-fig5de-'+s+'20261210/metrics.json')
           for s in ('author-', '')]
EPS = 1e-9
THRESHOLDS = (0.9, 0.95, 0.99, 1.0)


def visible(a, l, p):
    return 0.275 <= p <= (0.9 if (a, l) == (1, 2) else 1.0)


def validate(d):
    if d['algorithms'] != ['InsideOut', 'NaiveParHung'] or d['layouts'] != [
            'CHECKERBOARD', 'ZEBRA_HORIZONTAL', 'SEPARATE']:
        raise ValueError('Unexpected labels')
    ps = d['probabilities']
    if (ps != sorted(set(ps)) or any(not math.isfinite(p) or not 0 <= p <= 1 for p in ps)
            or d['shots_per_cell'] != 400):
        raise ValueError('Unexpected grid/budget')
    for key in ('successes', 'mean_success_time_ms', 'success_rate'):
        if (len(d[key]) != 2 or any(len(x) != 3 for x in d[key]) or
                any(len(x) != len(ps) for a in d[key] for x in a)):
            raise ValueError('Unexpected shape')
    for a in range(2):
        for l in range(3):
            for i in range(len(ps)):
                n, t = d['successes'][a][l][i], d['mean_success_time_ms'][a][l][i]
                if type(n) is not int or not 0 <= n <= 400:
                    raise ValueError('Invalid count')
                if (t is None) != (n == 0):
                    raise ValueError('Undefined time/count mismatch')
                if t is not None and (not math.isfinite(t) or t <= 0):
                    raise ValueError('Invalid mean')
                rate = d['success_rate'][a][l][i]
                if not math.isfinite(rate) or abs(rate-n/400) > EPS:
                    raise ValueError('Rate/count mismatch')


def crossings(points):
    roots = [dict(bracket=[p,p], probability=p) for p,y in points
             if y is not None and abs(y) <= EPS]
    for (p,y),(q,z) in zip(points, points[1:]):
        if y is not None and z is not None and y*z < 0 and min(abs(y),abs(z)) > EPS:
            roots.append(dict(bracket=[p,q], probability=p-y*(q-p)/(z-y)))
    return sorted(roots, key=lambda r:r['probability'])


def stats(points):
    vals = [y for _,y in points if y is not None]
    signed = absolute = width = 0.0
    for (p,y),(q,z) in zip(points,points[1:]):
        if y is None or z is None:
            continue
        w = q-p
        width += w
        signed += w*(y+z)/2
        absolute += (w*(y*y+z*z)/(2*(abs(y)+abs(z))) if y*z < 0
                     else w*(abs(y)+abs(z))/2)
    return dict(points=len(vals), point_mean_ms=sum(vals)/len(vals) if vals else None,
                point_mae_ms=sum(map(abs,vals))/len(vals) if vals else None,
                max_abs_ms=max(map(abs,vals)) if vals else None,
                negative_points=sum(y < -EPS for y in vals),
                positive_points=sum(y > EPS for y in vals),
                tied_points=sum(abs(y)<=EPS for y in vals),
                integrated_width=width, signed_area_ms_probability=signed,
                absolute_area_ms_probability=absolute,
                loading_weighted_mean_ms=signed/width if width else None,
                loading_weighted_mae_ms=absolute/width if width else None)


def optimum(d,a,l,indices):
    entries = [(d['mean_success_time_ms'][a][l][i],d['probabilities'][i],i)
               for i in indices if d['successes'][a][l][i] > 0]
    if not entries:
        return None
    t,p,i = min(entries)
    return dict(probability=p, mean_ms=t, successes=d['successes'][a][l][i],
                tied_probabilities=[q for v,q,_ in entries if abs(v-t)<=EPS])


def analyze(author,fresh):
    if (author['identity'],fresh['identity']) != ('author_data_recalculation','fresh_simulation'):
        raise ValueError('Unexpected source identities/order')
    for d in (author,fresh):
        validate(d)
    if author['probabilities'] != fresh['probabilities']:
        raise ValueError('Mismatched grids')
    ps = author['probabilities']
    rows, layouts = [], {}
    for l,label in enumerate(author['layouts']):
        curves = {k:[] for k in ('author','fresh','gap_shift')}
        filtered = {k:[] for k in curves}
        for i,p in enumerate(ps):
            if not all(visible(a,l,p) for a in range(2)):
                continue
            row = dict(layout=label,probability=p)
            gaps, safe = [], True
            for name,d in (('author',author),('fresh',fresh)):
                ns = [d['successes'][a][l][i] for a in range(2)]
                ts = [d['mean_success_time_ms'][a][l][i] for a in range(2)]
                gap = ts[0]-ts[1] if min(ns)>0 else None
                row.update({name+'_insideout_n':ns[0],name+'_parhungarian_n':ns[1],
                            name+'_status':'zero' if 0 in ns else 'low' if min(ns)<=10 else 'regular',
                            name+'_gap_ms':gap,
                            name+'_relative_gap_pct':100*gap/ts[1] if gap is not None else None})
                gaps.append(gap)
                safe = safe and min(ns)>10
            row['gap_shift_ms'] = gaps[1]-gaps[0] if None not in gaps else None
            for k,v in zip(curves,[*gaps,row['gap_shift_ms']]):
                curves[k].append((p,v))
                filtered[k].append((p,v if safe else None))
            rows.append(row)
        algorithms = {}
        for a,algorithm in enumerate(author['algorithms']):
            domain = [i for i,p in enumerate(ps) if visible(a,l,p)]
            both = [i for i in domain if all(d['successes'][a][l][i]>0 for d in (author,fresh))]
            opts = [optimum(d,a,l,both) for d in (author,fresh)]
            shifts = [(ps[i],fresh['mean_success_time_ms'][a][l][i]-author['mean_success_time_ms'][a][l][i]
                       if i in both else None) for i in domain]
            sensitivity = {}
            for threshold in THRESHOLDS:
                shared = [i for i,p in enumerate(ps) if all(
                    visible(b,l,p) and d['successes'][b][l][i]/400 >= threshold
                    for b in range(2) for d in (author,fresh))]
                sensitivity[str(threshold)] = dict(common_probabilities=[ps[i] for i in shared],
                    author=optimum(author,a,l,shared),fresh=optimum(fresh,a,l,shared))
            algorithms[algorithm] = dict(author_optimum=opts[0],fresh_optimum=opts[1],
                optimum_position_preserved=opts[0]['tied_probabilities']==opts[1]['tied_probabilities'] if all(opts) else None,
                optimum_delta_ms=opts[1]['mean_ms']-opts[0]['mean_ms'] if all(opts) else None,
                optimum_delta_pp=100*(opts[1]['probability']-opts[0]['probability']) if all(opts) else None,
                fresh_minus_author_curve=stats(shifts),
                zero_success={name:[ps[i] for i in domain if d['successes'][a][l][i]==0]
                              for name,d in (('author',author),('fresh',fresh))},
                low_success={name:[ps[i] for i in domain if 0<d['successes'][a][l][i]<=10]
                             for name,d in (('author',author),('fresh',fresh))},
                success_thresholds=sensitivity)
        layouts[label] = dict(curves={k:dict(stats=stats(v),crossings=crossings(v)) for k,v in curves.items()},
            excluding_any_low_success={k:dict(stats=stats(v),crossings=crossings(v)) for k,v in filtered.items()},
            algorithms=algorithms)
    return dict(paper_reproduced=False,analysis='offline_conditional_mean_curve_comparison',
        definition='gap=InsideOut-ParHungarian; gap_shift=fresh-author; unit ms',
        tolerance_ms=EPS,low_success_max=10,success_thresholds=THRESHOLDS,
        interpolation='linear in probability and ms; never bridge missing points',
        new_simulation_evaluations=0,layouts=layouts),rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    raw = [(BASE/p).read_bytes() for p in SOURCES]
    metrics,rows = analyze(*(json.loads(b) for b in raw))
    metrics['sources'] = [dict(path=p.as_posix(),sha256=hashlib.sha256(b).hexdigest()) for p,b in zip(SOURCES,raw)]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(metrics,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    with args.output.with_name('comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
