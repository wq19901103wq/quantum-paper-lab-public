"""Per-input survival-normalised CPF expectation; Python 3.11 stdlib."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

if __package__:
    from . import cpf_survival as survival
else:
    import cpf_survival as survival

SEGMENTS = 256
ROUNDING = 1e-12


def curvature(N, D, lo=0., hi=1.):
    """Exact formula, analytic supremum of |F''| on an interval."""
    if D[2] != 0 or min(D[0]+D[1]*lo, D[0]+D[1]*hi) <= 0:
        raise ValueError('positive linear denominator required')
    A, B, C = N
    d, e, _ = D
    return 2*abs(C*d*d-B*e*d+A*e*e)/min(d+e*lo, d+e*hi)**3


def sample(row, metric, segments=SEGMENTS):
    N, D = row[metric], row['survival']
    values = [survival.evaluate(N, D, k/segments)
              for k in range(segments+1)]
    M = curvature(N, D)
    return dict(values=values, curvature=M,
                chord_error=M/(8*segments**2),
                haar=sum((values[k]+values[k+1])/2
                         for k in range(segments))/segments,
                haar_error=M/(12*segments**2))


def hull(points):
    """Counterclockwise planar convex hull, collinear interior removed."""
    points = sorted(set(points))
    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    halves = []
    for seq in (points, list(reversed(points))):
        part = []
        for p in seq:
            while len(part) >= 2 and cross(part[-2], part[-1], p) <= 0:
                part.pop()
            part.append(p)
        halves.append(part[:-1])
    return halves[0]+halves[1] if len(points) > 1 else points


def certificate(rows, metric, papers, tolerance, segments=SEGMENTS):
    """Sufficient exclusions for every probability measure on [0,1]."""
    sampled = [sample(r, metric, segments) for r in rows]
    for i, r in enumerate(rows):
        low, high = survival.value_range(r[metric], r['survival'])
        L, U = papers[i]-tolerance, papers[i]+tolerance
        gap = max(L-high, low-U)
        if gap > ROUNDING:
            return dict(status='infeasible', kind='single_range', T=[r['T']],
                        curve_range=[low, high], target=[L, U], gap=gap)
    best = None
    for i, j in itertools.combinations(range(len(rows)), 2):
        x, y = sampled[i], sampled[j]
        points = list(zip(x['values'], y['values']))
        polygon = hull(points)
        for k, q in enumerate(polygon):
            p = polygon[k-1]
            dx, dy = q[0]-p[0], q[1]-p[1]
            norm = math.hypot(dx, dy)
            if norm == 0:
                continue
            for sign in (-1, 1):
                u, v = sign*dy/norm, -sign*dx/norm
                support = max(u*a+v*b for a, b in points)
                error = abs(u)*x['chord_error']+abs(v)*y['chord_error']
                rectangle_min = (u*papers[i]+v*papers[j]
                                 -tolerance*(abs(u)+abs(v)))
                gap = rectangle_min-support-error-ROUNDING
                if best is None or gap > best['gap']:
                    best = dict(status='unresolved', kind='pair_support',
                        T=[rows[i]['T'], rows[j]['T']], normal=[u, v],
                        sampled_support=support, chord_error=error,
                        curve_upper=support+error+ROUNDING,
                        rectangle_min=rectangle_min, gap=gap)
    if best is not None and best['gap'] > 0:
        best['status'] = 'infeasible'
    return best or dict(status='unresolved', kind='no_separator')


def run(output):
    fine = [survival.solve(a, T) for a in survival.AS for T in survival.TIMES]
    coarse = [survival.solve(a, T, h=.025)
              for a in survival.AS for T in survival.TIMES]
    changes = max(abs(survival.evaluate(r[m], r['survival'], k/SEGMENTS)
                      -survival.evaluate(c[m], c['survival'], k/SEGMENTS))
                  for r, c in zip(fine, coarse)
                  for m in ('projection', 'trace') for k in range(SEGMENTS+1))
    residual = max(abs(r['residual']) for r in fine)
    final = max(r['final_energy'] for r in fine)
    if changes > 1e-7 or residual > 1e-7 or final > 1e-8:
        raise ArithmeticError('ODE convergence or energy limit exceeded')
    reference = survival.REFERENCE.read_bytes()
    refs = {int(r['x']): float(r['paper'])
            for r in csv.DictReader(reference.decode('utf-8').splitlines())
            if r['figure'] == '2b'}
    if set(refs) != set(survival.TIMES) or not all(map(math.isfinite, refs.values())):
        raise ValueError('invalid figure 2b reference')
    papers = [refs[T] for T in survival.TIMES]
    comparison, summaries = [], {}
    for index, a in enumerate(survival.AS):
        rows = fine[index*5:index*5+5]
        summary = {}
        for metric in ('projection', 'trace'):
            result = certificate(rows, metric, papers, survival.TOL['2b'])
            result['coarse_certificate'] = certificate(
                coarse[index*5:index*5+5], metric, papers, survival.TOL['2b'])
            if result['status'] != result['coarse_certificate']['status']:
                raise ArithmeticError('coarse/fine decision differs')
            result['baselines'] = {}
            for baseline in ('equal', 'haar'):
                count = 0
                for row, paper in zip(rows, papers):
                    data = sample(row, metric)
                    value = (survival.evaluate(row[metric], row['survival'], .5)
                             if baseline == 'equal' else data['haar'])
                    error = 0. if baseline == 'equal' else data['haar_error']
                    delta = value-paper
                    within = abs(delta)+error <= survival.TOL['2b']
                    count += within
                    comparison.append(dict(a=a, metric=metric, baseline=baseline,
                        T=row['T'], paper=paper, value=value, delta=delta,
                        integration_error=error, tolerance=survival.TOL['2b'],
                        within=within))
                result['baselines'][baseline] = count
            summary[metric] = result
        summaries[str(a)] = summary
    result = dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
        expectation='E[N(p)/D(p)]', paper_reproduced=False,
        main_a=1., diagnostic_a=[.5, .25], segments=SEGMENTS,
        dt=.0125, coarse_dt=.025, tail=80, cases_per_grid=15,
        tolerance=survival.TOL['2b'], max_step_change=changes,
        max_balance_residual=residual, max_final_energy=final,
        reference_sha256=hashlib.sha256(reference).hexdigest(),
        dependency_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(survival.__file__),
                      Path(__file__).with_name('cpf_modes.py'),
                      Path(__file__).with_name('cpf_inputs.py'))},
        summaries=summaries, rows=fine, comparison=comparison)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n',
                      encoding='utf-8', newline='\n')
    with output.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(comparison[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparison)
    print(json.dumps(dict(summaries=summaries, max_step_change=changes,
                          max_balance_residual=residual, max_final_energy=final)))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
