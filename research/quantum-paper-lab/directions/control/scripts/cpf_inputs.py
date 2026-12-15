"""Common atomic input weight for Duan--Kimble Fig.2b (stdlib only)."""
import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

if __package__:
    from .cpf_modes import waves, inner, TIMES, AS, REFERENCE
else:
    from cpf_modes import waves, inner, TIMES, AS, REFERENCE

SIGNS = (-1, 1, 1, 1)
TOL = {'2b': .0006, '2c': .004, 'Pe': .001}


def evaluate(coeff, p):
    if not 0 <= p <= 1:
        raise ValueError('p outside [0,1]')
    return coeff[0] + p * (coeff[1] + p * coeff[2])


def coefficients(modes, weights):
    """F(p)=||B+p(A-B)||^2, projected onto f or traced over time."""
    norms = [math.sqrt(inner(u, u, weights).real) for u in modes]
    if min(norms) <= 0:
        raise ValueError('zero branch')
    v = [[x / norm for x in u] for u, norm in zip(modes, norms)]
    A = [(-x+y)/2 for x, y in zip(v[0], v[1])]
    B = [(x+y)/2 for x, y in zip(v[2], v[3])]
    d = [x-y for x, y in zip(A, B)]
    f = v[1]
    b, e = inner(f, B, weights), inner(f, d, weights)
    return dict(projection=[abs(b)**2, 2*(b.conjugate()*e).real, abs(e)**2],
                trace=[inner(B, B, weights).real,
                       2*inner(B, d, weights).real, inner(d, d, weights).real],
                gram=[[inner(x, y, weights).real for y in v] for x in v])


def solve(a, T, g=3, gamma=1., h=.0125):
    modes, weights, loss, residual, final = waves(T, g, a*gamma, h)
    return dict(a=a, T=T, g=g, gamma=gamma, Ps=loss, residual=residual,
                final_energy=final, **coefficients(modes, weights))


def value_range(coeff):
    points = [0., 1.]
    if coeff[2] != 0:
        vertex = -coeff[1]/(2*coeff[2])
        if 0 < vertex < 1:
            points.append(vertex)
    values = [evaluate(coeff, p) for p in points]
    return [min(values), max(values)]


def roots(coeff, target):
    c, b, a = coeff[0]-target, coeff[1], coeff[2]
    if abs(a) < 1e-15:
        return [] if abs(b) < 1e-15 else [-c/b]
    disc = b*b-4*a*c
    if disc < -1e-15:
        return []
    d = math.sqrt(max(0., disc))
    # Stable quadratic formula, including repeated roots.
    q = -.5*(b+math.copysign(d, b))
    return [-b/(2*a)] if q == 0 else [q/a, c/q]


def windows(coeff, paper, tolerance):
    """Closed feasible subsets of [0,1], including singleton solutions."""
    cuts = sorted(set([0., 1.] + [r for t in (paper-tolerance, paper+tolerance)
                                 for r in roots(coeff, t) if 0 <= r <= 1]))
    good = lambda p: abs(evaluate(coeff, p)-paper) <= tolerance+2e-14
    pieces = [[l, r] for l, r in zip(cuts, cuts[1:]) if good((l+r)/2)]
    pieces += [[p, p] for p in cuts if good(p)]
    merged = []
    for l, r in sorted(pieces):
        if merged and l <= merged[-1][1]+1e-14:
            merged[-1][1] = max(r, merged[-1][1])
        else:
            merged.append([l, r])
    return merged


def intersect(groups):
    result = [[0., 1.]]
    for group in groups:
        result = [[max(l, x), min(r, y)] for l, r in result for x, y in group
                  if max(l, x) <= min(r, y)]
    return result


def endpoint_difference(left, right):
    if len(left) != len(right):
        raise ArithmeticError('interval topology changed with step')
    return max((abs(x-y) for a, b in zip(left, right)
                for x, y in zip(a, b)), default=0.)


def run(outdir):
    cases = [(T, 3, 1.) for T in TIMES] + [(120, g, 1.) for g in range(2, 7)]
    cases += [(120, 25/8, 5.2/8)]
    fine = [solve(a, *case) for a in AS for case in cases]
    coarse = [solve(a, *case, h=.025) for a in AS for case in cases]
    changes = dict(coefficients=0., gram=0., Ps=0., interval_endpoints=0.)
    for r, c in zip(fine, coarse):
        # Sum bounds |delta F(p)| uniformly on [0,1].
        changes['coefficients'] = max(changes['coefficients'],
            *(sum(abs(x-y) for x, y in zip(r[k], c[k])) for k in ('projection', 'trace')))
        changes['gram'] = max(changes['gram'],
            max(abs(x-y) for rr, cc in zip(r['gram'], c['gram']) for x, y in zip(rr, cc)))
        changes['Ps'] = max(changes['Ps'], abs(r['Ps']-c['Ps']))
    data = REFERENCE.read_bytes()
    refs = {(r['figure'], int(r['x'])): float(r['paper'])
            for r in csv.DictReader(data.decode().splitlines())
            if r['figure'] in ('2b', '2c')}
    expected = {('2b', T) for T in TIMES} | {('2c', g) for g in range(2, 7)}
    if refs.keys() != expected or not all(math.isfinite(v) for v in refs.values()):
        raise ValueError('invalid reference grid')
    comparisons, summaries = [], {}
    def compare(fig, x, a, condition, p, paper, value, tolerance):
        comparisons.append(dict(figure=fig, x=x, a=a, condition=condition, p=p,
            paper=paper, value=value, delta=value-paper, tolerance=tolerance,
            within=abs(value-paper) <= tolerance))
    for index, a in enumerate(AS):
        rows, old = fine[index*11:(index+1)*11], coarse[index*11:(index+1)*11]
        summary = {}
        for metric in ('projection', 'trace'):
            per_T = {}
            for r, c in zip(rows[:5], old[:5]):
                T = r['T']
                per_T[str(T)] = windows(r[metric], refs['2b', T], TOL['2b'])
                changes['interval_endpoints'] = max(changes['interval_endpoints'],
                    endpoint_difference(per_T[str(T)], windows(c[metric], refs['2b', T], TOL['2b'])))
                compare('2b', T, a, metric, .5, refs['2b', T],
                        evaluate(r[metric], .5), TOL['2b'])
            joint = intersect(per_T.values())
            summary[metric] = dict(per_T=per_T, intersection=joint,
                value_ranges={str(r['T']): value_range(r[metric]) for r in rows[:5]})
            # Deterministic interior representative of each connected common window.
            for lo, hi in joint:
                p = (lo+hi)/2
                for r in rows[:5]:
                    compare('2b', r['T'], a, metric+'_common_p', p,
                        refs['2b', r['T']], evaluate(r[metric], p), TOL['2b'])
                compare('text', 'lab', a, metric+'_input_Pe', p, .008,
                        (1-p)*rows[-1]['Ps']/2, TOL['Pe'])
        for r in rows[5:10]:
            compare('2c', r['g'], a, 'Ps', .5, refs['2c', r['g']], r['Ps'], TOL['2c'])
        compare('text', 'lab', a, 'Pe_equal', .5, .008, rows[-1]['Ps']/4, TOL['Pe'])
        summary['input_leakage_p_window'] = windows(
            [rows[-1]['Ps']/2, -rows[-1]['Ps']/2, 0.], .008, TOL['Pe'])
        summary['counts_at_half'] = {metric: sum(r['within'] for r in comparisons
            if r['a'] == a and r['condition'] == metric)
            for metric in ('projection', 'trace', 'Ps', 'Pe_equal')}
        summary['Ps_passes_for_any_p'] = summary['counts_at_half']['Ps']
        for metric in ('projection', 'trace'):
            summary[metric]['with_input_leakage'] = intersect([
                summary[metric]['intersection'], summary['input_leakage_p_window']])
            summary[metric]['with_all_losses'] = (
                summary[metric]['with_input_leakage']
                if summary['Ps_passes_for_any_p'] == 5 else [])
        summaries[str(a)] = summary
    residual = max(r['residual'] for r in fine)
    if max(changes.values()) > 1e-6 or residual > 1e-7:
        raise ArithmeticError((changes, residual))
    result = dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
        paper_reproduced=False, main_a=1., diagnostic_a=[.5, .25],
        python=platform.python_version(), dt=.0125, coarse_dt=.025, tail=80,
        cases_per_grid=len(fine), tolerances=TOL,
        reference_sha256=hashlib.sha256(data).hexdigest(),
        dependency_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(__file__).with_name('cpf_modes.py'))},
        max_step_changes=changes, max_balance_residual=residual,
        max_final_energy=max(r['final_energy'] for r in fine),
        summaries=summaries, rows=fine, comparison=comparisons)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir/'metrics.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with (outdir/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(comparisons[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
    print(json.dumps(dict(summaries=summaries, max_step_changes=changes,
                          max_balance_residual=residual)))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outdir', type=Path, required=True)
    run(parser.parse_args().outdir)
