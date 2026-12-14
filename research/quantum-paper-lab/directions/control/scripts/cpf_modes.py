"""Time-mode trace of Duan--Kimble CPF; Python standard library only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REFERENCE = BASE / 'results/kimble-crosscheck-20261214/original.csv'
TIMES = (100, 120, 150, 180, 240)
AS = (1., .5, .25)


def inner(x, y, weights):
    """<x|y>, including complex waveforms."""
    return sum(w * complex(a).conjugate() * b for a, b, w in zip(x, y, weights))


def density(modes, weights, branch_normalize=False):
    """Return unnormalized survival block, or shape-only normalized block."""
    norms = [math.sqrt(inner(u, u, weights).real) for u in modes]
    if branch_normalize and min(norms) <= 0:
        raise ValueError('zero survival branch')
    return [[inner(v, u, weights) / (4 * norms[i] * norms[j]
             if branch_normalize else 4) for j, v in enumerate(modes)]
            for i, u in enumerate(modes)]


def fidelity(rho):
    signs = (-1, 1, 1, 1)
    return sum(signs[i] * signs[j] * rho[i][j] for i in range(4)
               for j in range(4)).real / 4


def rk4(c, b, g, decay, h, f0, fm, f1):
    def rhs(x, y, f):
        return -.5*x-g*y-f, g*x-decay*y
    k, l = rhs(c, b, f0)
    m, n = rhs(c+h*k/2, b+h*l/2, fm)
    p, q = rhs(c+h*m/2, b+h*n/2, fm)
    r, s = rhs(c+h*p, b+h*q, f1)
    return c+h*(k+2*m+2*p+r)/6, b+h*(l+2*n+2*q+s)/6


def waves(T, g, decay, h):
    if h <= 0:
        raise ValueError('positive step required')
    n, tail = round(T/h), round(80/h)
    if h <= 0 or abs(n*h-T)+abs(tail*h-80) > 1e-9:
        raise ValueError('step must divide pulse and tail intervals')
    raw = [math.exp(-((i*h/2-T/2)/(T/5))**2) for i in range(2*n+1)]
    norm = math.sqrt(h * sum(v*v*(.5 if i in (0,n) else 1)
                            for i, v in enumerate(raw[::2])))
    pulse = [v/norm for v in raw]
    f, empty, coupled, weights = [], [], [], []
    c0 = c = b = loss = 0.
    # Separate intervals avoid a trapezoid across the drive discontinuity.
    for driven, count in ((True, n), (False, tail)):
        for i in range(count+1):
            drive = pulse[2*i] if driven else 0.
            weight = h*(.5 if i in (0,count) else 1)
            f.append(drive)
            empty.append(drive+c0)
            coupled.append(drive+c)
            weights.append(weight)
            loss += weight*2*decay*b*b
            if i < count:
                f0, fm, f1 = pulse[2*i:2*i+3] if driven else (0.,0.,0.)
                c0, _ = rk4(c0, 0., 0., 0., h, f0, fm, f1)
                c, b = rk4(c, b, g, decay, h, f0, fm, f1)
    p0 = inner(empty, empty, weights).real
    p1 = inner(coupled, coupled, weights).real
    return (empty, f, coupled, f), weights, loss, max(
        abs(1-p0-c0*c0), abs(1-p1-loss-c*c-b*b)), max(c0*c0,c*c+b*b)


def solve(a, T, g, gamma=1., h=.0125):
    modes, w, loss, residual, final = waves(T, g, a*gamma, h)
    block = density(modes, w)
    survival = sum(block[i][i].real for i in range(4))
    rho = [[v/survival for v in row] for row in block]
    shape = density(modes, w, True)
    # Real resonant model; reject unexpected imaginary matrix components.
    matrices = {'survival_block': block, 'rho_conditional': rho, 'rho_branch': shape}
    if any(abs(v.imag)>1e-12 for mat in matrices.values() for row in mat for v in row):
        raise ArithmeticError('unexpected complex value')
    return dict(a=a, T=T, g=g, gamma=gamma, F_cond=fidelity(rho),
                F_branch=fidelity(shape), F_unconditional=fidelity(block),
                survival=survival, Ps=loss, Pe=loss/4, residual=residual,
                final_energy=final, direct_overlap=inner(modes[0], modes[2], w).real,
                **{k:[[v.real for v in row] for row in mat] for k,mat in matrices.items()})


def run(output):
    cases = [(T,3,1.) for T in TIMES] + [(120,g,1.) for g in range(2,7)] + [(120,25/8,5.2/8)]
    fine = [solve(a,*p) for a in AS for p in cases]
    changes = {k:0. for k in ('F_cond','F_branch','F_unconditional','Ps','matrix')}
    for row in fine:
        coarse = solve(row['a'],row['T'],row['g'],row['gamma'],h=.025)
        for k in changes:
            difference = (max(abs(row[name][i][j]-coarse[name][i][j])
                          for name in ('survival_block','rho_conditional','rho_branch')
                          for i in range(4) for j in range(4)) if k=='matrix'
                          else abs(row[k]-coarse[k]))
            changes[k] = max(changes[k],difference)
    residual = max(r['residual'] for r in fine)
    if max(changes.values())>1e-6 or residual>1e-7:
        raise ArithmeticError((changes,residual))
    # Read original figure values only after all simulation and convergence work.
    data = REFERENCE.read_bytes()
    refs = {(r['figure'],int(r['x'])):float(r['paper'])
            for r in csv.DictReader(data.decode().splitlines()) if r['figure'] in ('2b','2c')}
    expected = {('2b',T) for T in TIMES} | {('2c',g) for g in range(2,7)}
    if refs.keys()!=expected or not all(math.isfinite(v) for v in refs.values()):
        raise ValueError('unexpected reference grid')
    comparison = []
    for a in AS:
        rows = [r for r in fine if r['a']==a]
        for index,r in enumerate(rows):
            fig,x,paper,tol,metrics = (('2b',r['T'],refs['2b',r['T']],.0006,('F_cond','F_branch'))
                if index<5 else ('2c',r['g'],refs['2c',int(r['g'])],.004,('Ps',))
                if index<10 else ('text','lab',.008,.001,('Pe',)))
            for metric in metrics:
                value=r[metric]
                comparison.append(dict(figure=fig,x=x,a=a,T=r['T'],g=r['g'],gamma=r['gamma'],
                    condition=metric, paper=paper,value=value,delta=value-paper,
                    tolerance=tol,within=abs(value-paper)<=tol))
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.with_name('comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(comparison[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparison)
    counts={str(a):{metric:sum(r['within'] for r in comparison if r['a']==a and r['condition']==metric)
                   for metric in ('F_cond','F_branch','Ps','Pe')} for a in AS}
    result=dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
                paper_reproduced=False, main_a=1.,diagnostic_a=[.5,.25],dt=.0125,
                tail=80,reference_sha256=hashlib.sha256(data).hexdigest(),
                max_step_changes=changes,max_balance_residual=residual,
                max_final_energy=max(r['final_energy'] for r in fine),
                counts=counts,rows=fine,comparison=comparison)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result[k] for k in ('counts','max_step_changes','max_balance_residual')}))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
