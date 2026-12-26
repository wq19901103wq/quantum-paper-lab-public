"""Ralph & Huntington (2002), Eqs. (1)–(8), Figs. 2–3. All variances are in vacuum units."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
from xml.etree.ElementTree import parse

import numpy as np
from scipy.optimize import brentq, minimize_scalar

import ralph_unconditional_dense_coding as old

BASE = Path(__file__).resolve().parents[1] / 'results/ralph-variance-20261226'
BENCH = {'s': old.c_squeezed_homodyne, 'F': old.c_fock}
FIG2 = {'ideal': (0, 1.), 'noise': (2, 1.), 'loss': (0, .9)}
PANELS = {'3a': [(0, 1.), (2, 1.), (4, 1.)], '3b': [(0, 1.), (0, .95), (0, .9)]}


def capacity(v, n, b=0, eta=1.):
    """Each of two quadratures carries half of the total modulation variance."""
    modulation = 4*n+2-b-v-1/v
    if modulation < -1e-12:
        return None
    received = eta*max(0, modulation)/4
    noise = eta*v+(1-eta)
    return 2 * (.5*math.log1p(received/noise)/math.log(2))


def numeric(n, key, b=0, eta=1.):
    """Maximize on the physical domain before searching the descending branch."""
    a = 4*n+2-b
    if a <= 2:
        return None
    vmin = 2/(a+math.sqrt(a*a-4))
    target = BENCH[key](n)
    gap = lambda v: old.c_dense(v, n, b, eta)-target
    peak = minimize_scalar(lambda v: -gap(v), bounds=(vmin, 1), method='bounded',
                           options={'xatol': 1e-13, 'maxiter': 150})
    if not peak.success:
        raise ArithmeticError(peak.message)
    if -peak.fun <= 1e-13:  # A tangency is not a strict advantage.
        return None
    return brentq(gap, peak.x, 1., xtol=1e-14)


def bound(n, key, b=0, eta=1.):
    """Positive signal and strictly higher capacity correspond to an open interval."""
    q = 2*n if key == 's' else math.expm1(math.log1p(n)+n*math.log1p(1/n))
    a, t = 1+4*q, 4*n+2-b-4*q*(1-eta)/eta
    if t <= 2*math.sqrt(a):
        return None
    return (t+math.sqrt(t*t-4*a))/(2*a)


def geometry(path):
    """Convert Poppler stroke coordinates and filled hexagons to PDF points."""
    def numbers(text):
        return np.array([float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', text)])
    pts = numbers(path.get('d')).reshape(-1, 2)
    if path.get('transform'):
        sx, _, _, sy, tx, ty = numbers(path.get('transform'))
        return pts*(sx, sy)+(tx, ty), float(path.get('stroke-width'))*np.array([sx, sy])
    if len(pts) != 6:
        raise ValueError('Expected square-ended curve segment')
    size = np.abs(np.roll(pts, -1, axis=0)-pts)
    return pts, np.array([size[size[:, 1] == 0, 0].mean(), size[size[:, 0] == 0, 1].mean()])


def extract(folder, dest):
    # Path runs in the v1 PDF in drawing order, labelled from the arrows on pp. 14–15.
    regions = {
        '2': ([1, 166, 327, 495, 496, 497], ['ideal','noise','loss','F','s']),
        '3a': ([2, 190, 445, 741, 873, 1117, 1414], ['F0','F1','F2','s0','s1','s2']),
        '3b': ([1428, 1560, 1766, 1962, 2152, 2308, 2475], ['s0','F2','F1','F0','s1','s2'])}
    with dest.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['figure','curve','path','x','y','dx','dy'])
        for panel, (cuts, labels) in regions.items():
            page = 'f14.svg' if panel == '2' else 'f15.svg'
            paths = [p for p in parse(folder/page).iter() if p.get('d') and p.get('fill')]
            ticks, axis = geometry(paths[1427 if panel == '3b' else 0])
            y_end = 7 if panel == '2' else 11
            bottom, top = ticks[2, 1], ticks[2*y_end, 1]
            if panel == '3a':
                ticks, _ = geometry(paths[1])
            left, right = ticks[-22, 0], ticks[-2, 0]
            scale = np.array([1., 6.] if panel == '2' else [50., .5])/(right-left, top-bottom)
            for label, lo, hi in zip(labels, cuts, cuts[1:]):
                for index in range(lo, hi):
                    p = paths[index]
                    pts, width = geometry(p)
                    centers = pts.reshape(-1, 2, 2).mean(axis=1) if p.get('transform') else [pts.mean(axis=0)]
                    for center in centers:
                        xy = (center-(left, bottom))*scale
                        tol = (axis+width)*abs(scale)/2
                        w.writerow([panel, label, index, *[f'{z:.10f}' for z in (*xy, *tol)]])


def figure(source, dest):
    groups = {}
    with source.open() as f:
        for row in csv.DictReader(f):
            groups.setdefault((row['figure'], row['curve']), []).append(
                tuple(float(row[k]) for k in ('x','y','dx','dy')))
    stats = {}
    with dest.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['figure','curve','x','paper','theory','difference','lower','upper','passes'])
        for (panel, key), rows in groups.items():
            peak = None
            if panel != '2':
                b, eta = PANELS[panel][int(key[1])]
                fn = lambda x: bound(x, key[0], b, eta)
            elif key in FIG2:
                b, eta = FIG2[key]
                fn = lambda x: capacity(x, 5, b, eta)
                peak = old.v_opt_dense(5, b, eta)
            else:
                fn = lambda x: BENCH[key](5)
            failures, deviations = [], []
            for x, y, dx, dy in rows:
                v = fn(x)
                values = [fn(x-dx), fn(x+dx)]
                if peak is not None and x-dx <= peak <= x+dx:
                    values.append(fn(peak))
                if panel == '2' and values[0] is None:
                    values[0] = 0.
                if panel != '2' and values[0] is None and values[1] is not None:
                    # At the first crossing the two roots coalesce.
                    first = brentq(lambda z: old.c_dense(old.v_opt_dense(z,b,eta),z,b,eta)
                                   - BENCH[key[0]](z), x-dx, x+dx)
                    values[0] = old.v_opt_dense(first,b,eta)
                good = [q for q in values if q is not None]
                low, high = (min(good)-dy, max(good)+dy) if good else (None, None)
                ok = bool(good) and low <= y <= high
                if not ok:
                    failures.append(x)
                diff = None if v is None else v-y
                if diff is not None:
                    deviations.append((x, diff))
                w.writerow([panel, key, x, y, v, diff, low, high, ok])
            item = dict(count=len(rows), failed=len(failures), no_center=len(rows)-len(deviations),
                        worst=max(deviations, key=lambda pair: abs(pair[1])), first_fail=failures[:3])
            if panel == '2' and key in FIG2:
                curve = sorted(rows)
                for ref in BENCH:
                    level = groups['2', ref][0][1]
                    cross = [a+(c-a)*(y-level)/(y-z) for (a,y,*_), (c,z,*_) in zip(curve,curve[1:])
                             if y > level >= z]
                    item[ref] = dict(intersections=cross, analytic=bound(5, ref, *FIG2[key]))
            stats[panel+'-'+key] = item
    if len(stats) != 17:
        raise ValueError('incomplete figure')
    return stats


def channels():
    rows = []
    for n in (.1, .478, 1, 1.88, 5, 50):
        v = 1/(1+2*n)
        # Squeezed homodyne uses one quadrature. The geometric Fock law has mean n.
        refs = {'homodyne': (old.c_coherent_homodyne(n), math.log2(math.sqrt(1+4*n))),
                'heterodyne': (old.c_coherent_heterodyne(n), math.log1p(2*n/2)/math.log(2)),
                'squeezed': (BENCH['s'](n), .5*math.log2(1+(4*n+2-v-1/v)/v)),
                'Fock': (BENCH['F'](n), -math.log2(1/(1+n))-n*math.log2(n/(1+n)))}
        for b in (0, 2, 4):
            if b <= 4*n:
                refs[f'dense_b{b}'] = (old.c_dense_opt(n,b), capacity(2/(4*n+2-b),n,b))
        for label, (closed, value) in refs.items():
            rows.append(dict(n=n, label=label, formula=closed, calculated=value, delta=value-closed))
    crossings = {}
    for key, fn, paper, tol in [('c',old.c_coherent_homodyne,.478,.0005),
                                ('s',BENCH['s'],1,1e-12), ('F',BENCH['F'],1.88,.005)]:
        root = brentq(lambda n: capacity(1/(1+2*n),n)-fn(n), 1e-5, 5, xtol=1e-14)
        crossings[key] = dict(paper=paper, n=root, delta=root-paper, v=1/(1+2*root),
                              passed=abs(root-paper)<=tol)
    # Page 5 just above (7), solving (2) literally for Vs before dividing by 2V.
    v = 1/11
    vs = 2*(4*5+2-v/4-1/v)
    return dict(rows=rows, crossings=crossings, p5_literal_snr=vs/(2*v), eq8_snr=old.snr_dense(v,5),
                min_over_heterodyne=min(old.c_dense_opt(j/20)-old.c_coherent_heterodyne(j/20)
                                         for j in range(1,1001)))


def fixed(dest):
    results = {}
    with dest.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['curve','v','capacity','eq8','difference','gap_s','gap_F'])
        for label, (b, eta) in FIG2.items():
            gaps = {key: {} for key in BENCH}
            errors = []
            for i in range(1, 101):
                v = i/100
                c = capacity(v, 5, b, eta)
                if c is None:
                    w.writerow([label,v,None,None,None,None,None])
                    continue
                ref = old.c_dense(v, 5, b, eta)
                errors.append(abs(c-ref))
                for key, fn in BENCH.items():
                    gaps[key][i] = c-fn(5)
                w.writerow([label, v, c, ref, c-ref, gaps['s'][i], gaps['F'][i]])
            data = dict(physical=len(errors), max_error=max(errors))
            for key, values in gaps.items():
                last = max(i for i, val in values.items() if val > 0)
                exact = bound(5,key,b,eta)
                row = dict(upper=exact, numeric=numeric(5,key,b,eta), last=last/100,
                           margin=values[last], next_margin=values[last+1])
                if label == 'ideal':
                    quote = {'s':.48,'F':.33}[key]
                    row.update(quote=quote, difference=exact-quote, original=abs(exact-quote)<=.005,
                               feasible=last/100==quote and values[last]>0>=values[last+1])
                data[key] = row
            results[label] = data
    return results


def thresholds(dest):
    stats = {}
    with dest.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['panel','key','b','eta','n','numeric','analytic','delta','legacy'])
        for panel, settings in PANELS.items():
            for key in BENCH:
                previous = None
                for b, eta in settings:
                    values, diffs, missed, mismatch, reversals, ties = [], [], [], [], [], []
                    wrong = []
                    for i in range(1, 1001):
                        n = i/20
                        v = numeric(n,key,b,eta)
                        exact = bound(n,key,b,eta)
                        legacy = old.v_max_for_capacity(n,BENCH[key](n),b,eta)
                        diff = None
                        if (v is None) != (exact is None):
                            mismatch.append(n)
                        elif v is not None:
                            diff = v-exact
                            diffs.append(abs(diff))
                            if legacy is None:
                                missed.append(n)
                            elif abs(legacy-v) > 1e-8:
                                wrong.append(dict(n=n, legacy=legacy, upper=v))
                        if v is None and legacy is not None:
                            ties.append(n)
                        if v is not None and previous and (previous[i-1] is None or v >= previous[i-1]):
                            reversals.append(n)
                        values.append(v)
                        w.writerow([panel,key,b,eta,n,v,exact,diff,legacy])
                    previous = values
                    valid = [v for v in values if v is not None]
                    stats[f'{panel}-{key}-{b}-{eta}'] = dict(
                        count=len(values), feasible=len(valid), max_error=max(diffs), legacy_missed=missed,
                        legacy_nonwins=ties, legacy_wrong_bound=wrong,
                        mismatch=mismatch, reversals=reversals,
                        increasing=all(a<c for a,c in zip(valid,valid[1:])))
    return stats


def limit(key, eta):
    # Leading log2(n) cancels. The remaining dense coding gain is -log2(V + loss).
    offset = 1 if key == 's' else 1/math.log(2)
    gap = lambda v: -math.log2(v+(1-eta)/eta)-offset
    if eta < 1 and gap(0) <= 0:
        return None
    return brentq(gap, 1e-15, 1, xtol=1e-15)


def asymptotic():
    data = {}
    for key, (expected, efficiency, quotes) in {
            's': (.5, 2/3, [68,55]), 'F': (1/math.e,math.e/(1+math.e),[81,68])}.items():
        offset = 1 if key == 's' else 1/math.log(2)
        minimum = brentq(lambda e: math.log2(e/(1-e))-offset,.1,.99,xtol=1e-15)
        rows = []
        for eta, pct in zip([.85,.95],quotes):
            v = limit(key,eta)
            result = 100*(1-v)
            finite = 100*(1-bound(200,key,0,eta))
            rows.append(dict(eta=eta, pct=pct, calculated=result, delta=result-pct,
                             passed=abs(result-pct)<=.5, n200=finite, old_delta=finite-pct))
        data[key] = dict(ideal=limit(key,1.), delta=limit(key,1.)-expected, eta_min=minimum,
                         eta_delta=minimum-efficiency, squeezing=rows,
                         convergence=[dict(n=n,b=b,eta=e,upper=bound(n,key,b,e),limit=limit(key,e))
                                      for b,e in PANELS['3a']+PANELS['3b'][1:] for n in (50,200,1e5,1e9)])
    eta, measured = .87, 10**(-.5)
    inferred = (measured-(1-eta))/eta
    data['example'] = dict(eta=eta, measured=measured, input=inferred, upper=limit('F',eta),
                           n=1000, inferred_gap=capacity(inferred,1000,0,eta)-BENCH['F'](1000),
                           direct_gap=capacity(measured,1000,0,eta)-BENCH['F'](1000))
    return data


def run(output, svg_dir=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    source = BASE/'points.csv'
    if svg_dir:
        source = output.with_name('points.csv')
        extract(svg_dir,source)
    figures = figure(source, output.with_name('figure.csv'))
    ch = channels()
    grid = fixed(output.with_name('variance.csv'))
    th = thresholds(output.with_name('thresholds.csv'))
    high = asymptotic()
    counts = {p:sum(v['count'] for k,v in figures.items() if k.startswith(p+'-'))
              for p in ('2','3a','3b')}
    checks = dict(capacity=all(abs(r['delta'])<=1e-12 for r in ch['rows']),
                  crossings=all(r['passed'] for r in ch['crossings'].values()) and ch['min_over_heterodyne']>0,
                  figure=counts == {'2':498, '3a':4038, '3b':3987} and all(r['failed']==0 for r in figures.values()),
                  fixed=all(r['max_error']<=1e-8 and all(abs(r[k]['upper']-r[k]['numeric'])<=1e-8
                            for k in BENCH) for r in grid.values()),
                  examples=all(grid['ideal'][k]['feasible'] and
                               abs(figures['2-ideal'][k]['intersections'][0]-grid['ideal'][k]['quote'])<=.005
                               for k in BENCH),
                  thresholds=all(not (r['mismatch'] or r['reversals']) and r['increasing']
                                 and r['count']==1000 and r['max_error']<=1e-8 for r in th.values()),
                  limits=all(max(abs(high[k]['delta']),abs(high[k]['eta_delta']))<=1e-12 and
                             all(r['passed'] for r in high[k]['squeezing']) for k in BENCH),
                  measured=high['example']['inferred_gap']>0)
    result = dict(paper_reproduced=all(checks.values()), checks=checks, figure_counts=counts, channels=ch, figures=figures,
                  fixed=grid, thresholds=th, asymptotic=high,
                  original_thresholds=all(grid['ideal'][k]['original'] for k in BENCH),
                  inferred='第 8 页两位小数视为可行档，含推断设置，作者未确认。')
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--svg-dir', type=Path)
    args = parser.parse_args()
    print(run(args.output, args.svg_dir)['checks'])
