"""Physical survival-block fidelity for Duan--Kimble CPF Fig. 2b (stdlib).

For an atomic input weight p, |Phi_ai(p)> = sqrt(p)|0> + sqrt(1-p)|1>,
the surviving output modes u = (r0, f, r1, f) are NOT branch normalised.
Each basis component carries amplitude a_i(p) with |a_i|^2 = w_i(p):
  w_0h = w_0v = p/2,  w_1h = w_1v = (1-p)/2.
The unnormalised joint output rho_un(p) = sum_ij a_i a_j* |i><j| otimes |u_i><u_j|.
Tracing the time mode gives the reduced atomic x polarisation state; its
overlap with the ideal reduced state defines F_trace(p).  Projecting the
(conditional, pure) output onto the ideal state defines F_proj(p).  Both are
divided by the physical survival probability D(p) = sum_i w_i <u_i|u_i>,
so they are ratios of a quadratic by a linear function of p.

Projection and trace numerators are computed analytically from the Gram matrix
of the four output modes together with the input-shape overlaps <f|u_i>; the
feasible p sets are closed intervals on [0,1] solved from the quadratic
N(p) - target*D(p) = 0 with the same cut-and-check algorithm as cpf_inputs.

Per-branch normalisation is deliberately not recomputed: it is reported in
CPF_INPUTS_COMPARISON and CPF_MODES_COMPARISON.  This script only adds the
physical survival-block joint normalisation for the same model.
"""
import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

if __package__:
    from .cpf_modes import waves, inner, TIMES, AS, REFERENCE
    from .cpf_inputs import roots, windows, intersect, endpoint_difference
else:
    from cpf_modes import waves, inner, TIMES, AS, REFERENCE
    from cpf_inputs import roots, windows, intersect, endpoint_difference

SIGNS = (-1, 1, 1, 1)
# |a_i(p)|^2 = w_i = WC[i] + WS[i]*p
WC = (0., 0., .5, .5)
WS = (.5, .5, -.5, -.5)
TOL = {'2b': .0006, '2c': .004, 'Pe': .001}


def quadratic(coeff, p):
    if not 0 <= p <= 1:
        raise ValueError('p outside [0,1]')
    return coeff[0] + p * (coeff[1] + p * coeff[2])


def evaluate(N, D, p):
    return quadratic(N, p) / quadratic(D, p)


def rationals(modes, weights):
    """Coefficients of F_proj, F_trace and the survival denominator in p.

    Returns numerator quadratics 'projection' and 'trace', the linear
    denominator 'survival', the Gram matrix and the input-shape overlaps.
    """
    G = [[inner(v, u, weights).real for v in modes] for u in modes]
    o = [inner(modes[1], u, weights).real for u in modes]
    d = [sum(WC[i]*G[i][i] for i in range(4)),
         sum(WS[i]*G[i][i] for i in range(4)), 0.]
    trace = [0., 0., 0.]
    for i in range(4):
        for j in range(4):
            q = SIGNS[i]*SIGNS[j]*G[i][j]
            trace[0] += q*WC[i]*WC[j]
            trace[1] += q*(WC[i]*WS[j] + WC[j]*WS[i])
            trace[2] += q*WS[i]*WS[j]
    a0 = sum(SIGNS[i]*WC[i]*o[i] for i in range(4))
    a1 = sum(SIGNS[i]*WS[i]*o[i] for i in range(4))
    projection = [a0*a0, 2*a0*a1, a1*a1]
    return dict(projection=projection, trace=trace, survival=d, gram=G,
                overlaps=dict(m=o[0], n=o[2], G00=G[0][0], G22=G[2][2]))


def solve(a, T, g=3., gamma=1., h=.0125):
    modes, weights, loss, residual, final = waves(T, g, a*gamma, h)
    return dict(a=a, T=T, g=g, gamma=gamma, Ps=loss, residual=residual,
                final_energy=final, **rationals(modes, weights))


def value_range(N, D):
    """Min/max of F(p)=N(p)/D(p) on [0,1] (D>0, no poles)."""
    points = [0., 1.]
    c, b, a = (N[1]*D[0] - N[0]*D[1]), (2*N[2]*D[0]), (N[2]*D[1])
    for r in roots([c, b, a], 0.):
        if 0 < r < 1:
            points.append(r)
    return [min(evaluate(N, D, p) for p in points),
            max(evaluate(N, D, p) for p in points)]


def windows_rational(N, D, paper, tolerance):
    """Closed subsets of [0,1] where |N(p)/D(p)-paper| <= tolerance."""
    lo, hi = paper - tolerance, paper + tolerance
    cuts = [0., 1.]
    for t in (lo, hi):
        c = [N[k] - t*D[k] for k in range(3)]
        cuts += [r for r in roots(c, 0.) if 0 <= r <= 1]
    cuts = sorted(set(cuts))
    good = lambda p: abs(evaluate(N, D, p) - paper) <= tolerance + 1e-14
    pieces = [[l, r] for l, r in zip(cuts, cuts[1:]) if good((l+r)/2)]
    pieces += [[p, p] for p in cuts if good(p)]
    merged = []
    for l, r in sorted(pieces):
        if merged and l <= merged[-1][1] + 1e-14:
            merged[-1][1] = max(r, merged[-1][1])
        else:
            merged.append([l, r])
    return merged


def run(output):
    cases = [(T, 3, 1.) for T in TIMES] + [(120, g, 1.) for g in range(2, 7)]
    cases += [(120, 25/8, 5.2/8)]
    fine = [solve(a, *case) for a in AS for case in cases]
    coarse = [solve(a, *case, h=.025) for a in AS for case in cases]
    changes = dict(projection=0., trace=0., survival=0., gram=0., Ps=0.,
                   interval_endpoints=0.)
    for r, c in zip(fine, coarse):
        for key in ('projection', 'trace'):
            changes[key] = max(changes[key],
                               sum(abs(x-y) for x, y in zip(r[key], c[key])))
        changes['survival'] = max(changes['survival'],
                                  sum(abs(x-y) for x, y in zip(r['survival'],
                                                               c['survival'])))
        changes['gram'] = max(changes['gram'], max(
            abs(x-y) for rr, cc in zip(r['gram'], c['gram'])
            for x, y in zip(rr, cc)))
        changes['Ps'] = max(changes['Ps'], abs(r['Ps'] - c['Ps']))
    residual = max(r['residual'] for r in fine)
    # Original figure values are read only after all simulation work.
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

    for idx, a in enumerate(AS):
        rows, old = fine[idx*11:(idx+1)*11], coarse[idx*11:(idx+1)*11]
        summary = {}
        for metric in ('projection', 'trace'):
            per_T = {}
            for r, c in zip(rows[:5], old[:5]):
                T = r['T']
                per_T[str(T)] = windows_rational(r[metric], r['survival'],
                                                 refs['2b', T], TOL['2b'])
                changes['interval_endpoints'] = max(changes['interval_endpoints'],
                    endpoint_difference(per_T[str(T)], windows_rational(
                        c[metric], c['survival'], refs['2b', T], TOL['2b'])))
                compare('2b', T, a, metric, .5, refs['2b', T],
                        evaluate(r[metric], r['survival'], .5), TOL['2b'])
            joint = intersect(list(per_T.values()))
            summary[metric] = dict(per_T_windows=per_T, intersection=joint,
                value_ranges={str(r['T']): value_range(r[metric], r['survival'])
                              for r in rows[:5]})
            for lo, hi in joint:
                p = (lo+hi)/2
                for r in rows[:5]:
                    compare('2b', r['T'], a, metric+'_common_p', p,
                            refs['2b', r['T']],
                            evaluate(r[metric], r['survival'], p), TOL['2b'])
                compare('text', 'lab', a, metric+'_input_Pe', p, .008,
                        (1-p)*rows[-1]['Ps']/2, TOL['Pe'])
        for r in rows[5:10]:
            compare('2c', r['g'], a, 'Ps', .5, refs['2c', r['g']], r['Ps'], TOL['2c'])
        compare('text', 'lab', a, 'Pe_equal', .5, .008, rows[-1]['Ps']/4, TOL['Pe'])
        leakage = windows([rows[-1]['Ps']/2, -rows[-1]['Ps']/2, 0.], .008, TOL['Pe'])
        summary['text_pe_window_p'] = leakage
        summary['counts_at_half'] = {m: sum(r['within'] for r in comparisons
            if r['a'] == a and r['condition'] == m)
            for m in ('projection', 'trace', 'Ps', 'Pe_equal')}
        for metric in ('projection', 'trace'):
            summary[metric]['with_text_pe'] = intersect([
                summary[metric]['intersection'], leakage])
            summary[metric]['with_all_losses'] = (
                summary[metric]['with_text_pe']
                if summary['counts_at_half']['Ps'] == 5 else [])
        summaries[str(a)] = summary
    if max(changes.values()) > 1e-6 or residual > 1e-7:
        raise ArithmeticError((changes, residual))
    result = dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
        paper_reproduced=False, main_a=1., diagnostic_a=[.5, .25],
        python=platform.python_version(), dt=.0125, coarse_dt=.025, tail=80,
        cases_per_grid=len(fine), tolerances=TOL,
        reference_sha256=hashlib.sha256(data).hexdigest(),
        dependency_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__),
                      Path(__file__).with_name('cpf_modes.py'),
                      Path(__file__).with_name('cpf_inputs.py'))},
        max_step_changes=changes, max_balance_residual=residual,
        max_final_energy=max(r['final_energy'] for r in fine),
        summaries=summaries, rows=fine, comparison=comparisons)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(comparisons[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
    print(json.dumps(dict(summaries=summaries, max_step_changes=changes,
                          max_balance_residual=residual)))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)