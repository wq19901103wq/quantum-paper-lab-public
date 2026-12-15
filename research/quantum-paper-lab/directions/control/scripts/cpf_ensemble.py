"""Common emitted atomic pure-state ensembles; Python 3.11 standard library."""
import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path
from cpf_survival import solve, AS, TIMES, REFERENCE, TOL

EPS = 2e-13


def mean_value(N, D, mu, v):
    if not (0 <= mu <= 1 and mu*mu-EPS <= v <= mu+EPS):
        raise ValueError("infeasible moments")
    return (N[0]+N[1]*mu+N[2]*v)/(D[0]+D[1]*mu)


def band(N, D, target, tol):
    """Each returned (c,b,a) means c+b*mu+a*v >= 0."""
    lo, hi = target-tol, target+tol
    return [[N[0]-lo*D[0], N[1]-lo*D[1], N[2]],
            [hi*D[0]-N[0], hi*D[1]-N[1], -N[2]]]


def real_roots(c, b, a):
    if abs(a) < 1e-18:
        return [] if abs(b) < 1e-18 else [-c/b]
    disc = b*b-4*a*c
    # Scale the discriminant tolerance; do not turn negative regions into roots.
    if disc < -1e-15*max(b*b, abs(4*a*c), 1e-30):
        return []
    q = -.5*(b+math.copysign(math.sqrt(max(0., disc)), b))
    return [-b/(2*a)] if q == 0 else [q/a, c/q]


def replay(mu, v):
    """Two emitted atoms: p=0 or p=v/mu; phase may be fixed."""
    if mu == 0 or v == 0:
        return [[0., 1.]]
    t = v/mu
    w = mu*mu/v
    return [[0., max(0., 1-w)], [t, min(1., w)]]


def feasible(planes):
    """Vertical decomposition of a closed convex moment region.

    Boundary order changes only at line-line or line-parabola intersections.
    Check every critical abscissa as well as open-cell midpoints, including
    isolated feasible points and vertical constraints.
    """
    lines = list(planes)+[[0., 1., -1.]]  # v <= mu
    cuts = [0., 1.]
    for c, b, a in lines:
        cuts.extend(real_roots(c, b, a))  # line meets v=mu^2
        if a == 0 and b != 0:
            cuts.append(-c/b)
    for i, (c, b, a) in enumerate(lines):
        for C, B, A in lines[:i]:
            det = b*A-B*a
            if abs(det) > 1e-24:
                cuts.append((a*C-A*c)/det)
    cuts = sorted(set(max(0., min(1., x)) for x in cuts
                      if math.isfinite(x) and -EPS <= x <= 1+EPS))

    def section(x):
        low, high = x*x, x
        for c, b, a in planes:
            if a > 0:
                low = max(low, -(c+b*x)/a)
            elif a < 0:
                high = min(high, -(c+b*x)/a)
            elif c+b*x < -EPS:
                return None
        if low > high+EPS:
            return None
        y = min(x, max(x*x, (low+high)/2))
        if any(c+b*x+a*y < -EPS for c, b, a in planes):
            return None
        return [x, y]

    pieces, points = [], []
    for x in cuts:
        p = section(x)
        if p is not None:
            pieces.append([x, x])
            points.append(p)
    for l, r in zip(cuts, cuts[1:]):
        p = section((l+r)/2)
        if p is not None:
            pieces.append([l, r])
            points.append(p)
    merged = []
    for l, r in sorted(pieces):
        if merged and l <= merged[-1][1]+EPS:
            merged[-1][1] = max(merged[-1][1], r)
        else:
            merged.append([l, r])
    witness = points[0] if points else None
    return dict(nonempty=bool(points), mu_intervals=merged, witness=witness,
                distribution=replay(*witness) if witness else None,
                inequalities=planes)


def compare_regions(fine, coarse):
    if fine['nonempty'] != coarse['nonempty']:
        raise ArithmeticError("coarse/fine feasibility differs")
    f, c = fine['mu_intervals'], coarse['mu_intervals']
    if len(f) != len(c):
        raise ArithmeticError("coarse/fine region topology differs")
    return max([abs(x-y) for u, v in zip(f, c) for x, y in zip(u, v)]+[0.])


def run(output):
    cases = [(T, 3., 1.) for T in TIMES]
    cases += [(120, g, 1.) for g in range(2, 7)]
    cases += [(120, 25/8, 5.2/8)]
    fine = [solve(a, *case) for a in AS for case in cases]
    coarse = [solve(a, *case, h=.025) for a in AS for case in cases]
    changes = {k: 0. for k in ('projection', 'trace', 'survival', 'gram', 'Ps',
                               'region_endpoints')}
    for r, c in zip(fine, coarse):
        for k in ('projection', 'trace', 'survival'):
            changes[k] = max(changes[k], sum(abs(x-y) for x,y in zip(r[k], c[k])))
        changes['gram'] = max(changes['gram'], max(abs(x-y)
            for rr, cc in zip(r['gram'], c['gram']) for x,y in zip(rr,cc)))
        changes['Ps'] = max(changes['Ps'], abs(r['Ps']-c['Ps']))
    data = REFERENCE.read_bytes()
    refs = {(r['figure'], int(r['x'])): float(r['paper'])
            for r in csv.DictReader(data.decode('utf-8').splitlines())
            if r['figure'] in ('2b', '2c')}
    expected = {('2b', T) for T in TIMES}|{('2c', g) for g in range(2,7)}
    if refs.keys() != expected or not all(math.isfinite(x) for x in refs.values()):
        raise ValueError("reference grid")
    comparison, summaries = [], {}

    def record(fig, x, a, metric, ensemble, mu, v, paper, value, tol):
        comparison.append(dict(figure=fig, x=x, a=a, metric=metric,
            ensemble=ensemble, mu=mu, v=v, paper=paper, value=value,
            delta=value-paper, tolerance=tol, within=abs(value-paper)<=tol))

    for i, a in enumerate(AS):
        rows, old = fine[11*i:11*i+11], coarse[11*i:11*i+11]
        summary = {}
        for metric in ('projection', 'trace'):
            planes, oldplanes, per_T = [], [], {}
            for r, c in zip(rows[:5], old[:5]):
                p = band(r[metric], r['survival'], refs['2b',r['T']], TOL['2b'])
                q = band(c[metric], c['survival'], refs['2b',r['T']], TOL['2b'])
                region = feasible(p)
                changes['region_endpoints'] = max(changes['region_endpoints'],
                    compare_regions(region, feasible(q)))
                per_T[str(r['T'])] = region
                planes += p
                oldplanes += q
                for name, mu, v in [('fixed_half', .5, .25), ('Haar', .5, 1/3)]:
                    record('2b', r['T'], a, metric, name, mu, v,
                           refs['2b',r['T']], mean_value(r[metric], r['survival'],mu,v),
                           TOL['2b'])
            joint = feasible(planes)
            changes['region_endpoints'] = max(changes['region_endpoints'],
                compare_regions(joint, feasible(oldplanes)))
            ps = rows[-1]['Ps']
            pe = [[ps/2-.007, -ps/2, 0.], [.009-ps/2, ps/2, 0.]]
            joint_pe = feasible(planes+pe)
            oldps = old[-1]['Ps']
            oldpe = [[oldps/2-.007, -oldps/2, 0.],
                     [.009-oldps/2, oldps/2, 0.]]
            changes['region_endpoints'] = max(changes['region_endpoints'],
                compare_regions(joint_pe, feasible(oldplanes+oldpe)))
            loss_ok = all(abs(r['Ps']-refs['2c',r['g']])<=TOL['2c']
                          for r in rows[5:10])
            summary[metric] = dict(per_T=per_T, common=joint, with_Pe=joint_pe,
                with_all_losses=joint_pe['nonempty'] and loss_ok,
                counts={name: sum(r['within'] for r in comparison if r['a']==a
                    and r['metric']==metric and r['ensemble']==name)
                    for name in ('fixed_half','Haar')})
            if joint['nonempty']:
                mu,v = joint['witness']
                for r in rows[:5]:
                    record('2b',r['T'],a,metric,'common_witness',mu,v,
                           refs['2b',r['T']],mean_value(r[metric],r['survival'],mu,v),
                           TOL['2b'])
        for r in rows[5:10]:
            record('2c',r['g'],a,'Ps','input_independent','','',
                   refs['2c',r['g']],r['Ps'],TOL['2c'])
        record('text','lab',a,'Pe','fixed_half',.5,.25,.008,rows[-1]['Ps']/4,TOL['Pe'])
        summaries[str(a)] = summary
    residual = max(r['residual'] for r in fine)
    final = max(r['final_energy'] for r in fine)
    if max(changes.values()) > 1e-6 or residual > 1e-7:
        raise ArithmeticError((changes,residual))
    files = [Path(__file__).with_name(n) for n in
             ('cpf_ensemble.py','cpf_survival.py','cpf_inputs.py','cpf_modes.py')]
    result = dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
        python=platform.python_version(), metric='E[N]/E[D], not E[F]',
        main_a=1., diagnostic_a=[.5,.25], dt=.0125, coarse_dt=.025,
        tail=80, cases_per_grid=len(fine), tolerances=TOL,
        paper_reproduced=False, reference_sha256=hashlib.sha256(data).hexdigest(),
        dependency_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        max_step_changes=changes,max_balance_residual=residual,
        max_final_energy=final,summaries=summaries,rows=fine,comparison=comparison)
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with output.with_name('comparison.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(comparison[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparison)
    print(json.dumps(dict(python=result['python'],changes=changes,residual=residual,
        final_energy=final,summary={a:{m:dict(counts=s[m]['counts'],
        common=s[m]['common']['nonempty']) for m in ('projection','trace')}
        for a,s in summaries.items()})))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    run(parser.parse_args().output)
