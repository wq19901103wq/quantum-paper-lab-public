"""固定归档演化，计算接收原子 CPTP 振幅阻尼通道（仅标准库）。"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import cirac_inputs as archived

TOL = archived.TOL
ROUND = archived.ROUND
SOURCE = archived.SOURCE


def kraus(p, r):
    """基序(g,e)；Im z取正根，其符号不影响本次保真度。"""
    if not (0 <= p <= 1+ROUND and r*r <= p+ROUND):
        raise ValueError('invalid amplitude')
    p = min(p, 1.)
    z = complex(r, math.sqrt(max(0., p-r*r)))
    return (((1., 0.), (0., z)), ((0., math.sqrt(1-p)), (0., 0.)))


def evolve(p, r, rho):
    out = [[0j, 0j], [0j, 0j]]
    for k in kraus(p, r):
        for i in range(2):
            for j in range(2):
                out[i][j] += sum(k[i][a]*rho[a][b]*complex(k[j][b]).conjugate()
                                 for a in range(2) for b in range(2))
    return out


def fidelity(p, r, w, phase=0.):
    psi = (complex(math.sqrt(1-w)),
           math.sqrt(w)*complex(math.cos(phase), math.sin(phase)))
    rho = [[a*b.conjugate() for b in psi] for a in psi]
    out = evolve(p, r, rho)
    return sum(psi[i].conjugate()*out[i][j]*psi[j]
               for i in range(2) for j in range(2)).real


def coefficients(p, r):
    return 2*r-1-p, 2*(p-r)


def average(p, r, m, n):
    a, b = coefficients(p, r)
    return 1+a*m+b*n


def worst(p, r):
    a, b = coefficients(p, r)
    candidates = [0., 1.]
    if b > 0 and 0 < -a/(2*b) < 1:
        candidates.append(-a/(2*b))
    return min((average(p, r, w, w*w), w) for w in candidates)


def analyze():
    source_rows, max_ulp = archived.load()
    rows = []
    kraus_gap = 0.
    for old in source_rows:
        p, r = old['probability'], old['real_amplitude']
        a, b = coefficients(p, r)
        value, w = worst(p, r)
        row = dict(gamma=old['gamma'], kappa_extra=old['kappa_extra'],
                   paper=old['paper'], probability=p, real_amplitude=r,
                   imaginary_squared=old['imaginary_squared'],
                   no_jump_equal=archived.projection(p, r, .5, .25),
                   a=a, b=b, equal=fidelity(p, r, .5),
                   haar=average(p, r, .5, 1/3), worst=value, worst_w=w)
        # Haar在w上均匀；三节点Simpson对二次式精确，不依赖矩公式。
        haar_kraus = (fidelity(p,r,0)+4*fidelity(p,r,.5)+fidelity(p,r,1))/6
        kraus_gap = max(kraus_gap, abs(row['equal']-average(p,r,.5,.25)),
                        abs(haar_kraus-row['haar']), abs(fidelity(p,r,w)-value))
        for name in ('equal', 'haar', 'worst', 'probability', 'no_jump_equal'):
            row[name+'_delta'] = row[name]-row['paper']
        rows.append(row)
    vertices, certificate = archived.feasible(rows, TOL)
    lo, hi = 0., 1.
    for _ in range(60):
        mid = (lo+hi)/2
        if archived.feasible(rows, mid)[0]:
            hi = mid
        else:
            lo = mid
    summaries = []
    for gamma in (0., .01, .05):
        group = [r for r in rows if r['gamma'] == gamma]
        models = {}
        for name in ('equal', 'haar', 'worst', 'probability', 'no_jump_equal'):
            errors = [abs(r[name+'_delta']) for r in group]
            models[name] = dict(within=sum(e <= TOL for e in errors),
                                max_abs=max(errors), mean_abs=sum(errors)/len(errors))
        summaries.append(dict(gamma=gamma, points=len(group), models=models, endpoint=group[-1]))
    metrics = dict(points=len(rows), tolerance=TOL, arithmetic_allowance=ROUND,
                   source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                   source='results/cirac-loss-1997-20261214/comparison.csv',
                   csv_max_decimal_distance_ulp=max_ulp,
                   model='K0=diag(1,z); K1=sqrt(1-p)|g><e|; environment unobserved',
                   formula='F=1+(2*Re(z)-1-p)*m+2*(p-Re(z))*n',
                   physical_domain='0<=m<=1, m*m<=n<=m',
                   outer_domain='0<=n<=m<=1',
                   common_distribution_excluded=not bool(vertices),
                   common_pure_input_excluded=not bool(vertices),
                   outer_vertices=vertices, certificate=certificate,
                   outer_minimax_lower_bound=lo, outer_minimax_upper_bound=hi,
                   kraus_formula_max_gap=kraus_gap, summaries=summaries)
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
