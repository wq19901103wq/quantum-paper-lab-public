"""Coherent common-bypass-delay diagnostic; Python 3.11 standard library."""
import argparse
import cmath
import csv
import hashlib
import json
import math
from pathlib import Path

from cpf_joint import (TIMES, TOL, LAB, PAPER_PE, REFERENCE, reference_values,
                       loss_intervals, loss_ps, exclude_large_decay, monotone_proof)
from cpf_spectrum import spectrum, transfer

DELAY = (0., 4.85892)
PEAK_DELAY = (.85892, 4.85892)
NA, ND = 16, 64
NUMERIC_MARGIN = 1e-6


def kernel(a, T, samples=4096, padding=8, cutoff=32.):
    """Positive-frequency pairing, with actual quadrature weights."""
    data = []
    for w, weight in spectrum(T, samples, padding):
        if abs(w) <= cutoff:
            r0, _ = transfer(w, 0, 1., a)
            r1, _ = transfer(w, 3, 1., a)
            data.append((w, weight, r0, r1))
    return data


def evaluate(data, d, matrices=False):
    mass = math.fsum(w for _, w, _, _ in data)
    p0 = math.fsum(w*abs(r0)**2 for _, w, r0, _ in data)
    p1 = math.fsum(w*abs(r1)**2 for _, w, _, r1 in data)
    norms = (math.sqrt(p0), math.sqrt(mass), math.sqrt(p1), math.sqrt(mass))
    block = [[0j]*4 for _ in range(4)] if matrices else None
    shape = cond = deriv_shape = deriv_cond = 0.
    for omega, weight, r0, r1 in data:
        v = cmath.exp(-1j*omega*d)
        modes = (r0, v, r1, v)
        s = -r0+2*v+r1
        q = -r0/norms[0]+2*v/norms[1]+r1/norms[2]
        sp = -2j*omega*v
        shape += weight*abs(q)**2/16
        cond += weight*abs(s)**2/16
        deriv_shape += weight*(q.conjugate()*sp/norms[1]).real/8
        deriv_cond += weight*(s.conjugate()*sp).real/8
        if matrices:
            for i in range(4):
                for j in range(4):
                    block[i][j] += weight*modes[i]*modes[j].conjugate()/4
    survival = (p0+p1+2*mass)/4
    result = dict(F_branch=shape, F_cond=cond/survival,
                  F_unconditional=cond, survival=survival, Ps=mass-p1,
                  d_branch=deriv_shape, d_cond=deriv_cond/survival)
    if matrices:
        encode = lambda mat: [[[z.real, z.imag] for z in row] for row in mat]
        result.update(survival_block=encode(block),
                      rho_conditional=encode([[z/survival for z in row] for row in block]),
                      rho_branch=encode([[z/(norms[i]*norms[j]) for j,z in enumerate(row)]
                                         for i,row in enumerate(block)]))
    return result


def derivative_bounds(a_lo, a_hi, T=100, **kw):
    """Uniform bounds for a derivative and delay second derivative of F.

    D modulus >= g²+a_lo/2-w² on the low band. Else use
    |D|²=(g²-w²)²+w²/4+g²a+(w²+1/4)a², increasing in a.
    |d_a R|=g²/|D|². Normalizing a mode costs at most 2||u'||/||u||.
    F=||-u0+2v+u1||²/16; normalized sum norm <=4.
    For physical conditional F=N/p: |N'|<=||u1'||/2,
    |p'|<=||u1'||/2, p >=(3+min P1)/4.
    """
    data = kernel((a_lo+a_hi)/2, T, **kw)
    mass = math.fsum(w for _,w,_,_ in data)
    moment2 = math.fsum(w*o*o for o,w,_,_ in data)
    sensitivity2 = 0.
    for o,w,_,_ in data:
        den = (9-o*o)**2+o*o/4+9*a_lo+(o*o+.25)*a_lo*a_lo
        sensitivity2 += w*(9/den)**2
    L = math.sqrt(sensitivity2)
    p1min = mass-loss_ps(a_hi, T, 3, 1., **kw)
    pmin = (3*mass+p1min)/4
    return dict(a_branch=L/math.sqrt(p1min),
                a_cond=L*math.sqrt(mass)/pmin,
                dd_branch=(1.25/mass+.25/math.sqrt(mass*p1min))*moment2,
                dd_cond=1.5*moment2/pmin)


def cover(a_lo, a_hi, **kw):
    """Every rectangular cell bounded by center, exact d derivative and F''."""
    bounds = derivative_bounds(a_lo, a_hi, **kw)
    da = (a_hi-a_lo)/NA
    dd = (DELAY[1]-DELAY[0])/ND
    refs = reference_values()
    target = refs['2b','100']
    summary = {m:dict(lower=1., upper=0., unresolved_cells=0, cells=NA*ND)
               for m in ('branch','cond')}
    for i in range(NA):
        data = kernel(a_lo+(i+.5)*da, 100, **kw)
        for j in range(ND):
            d = DELAY[0]+(j+.5)*dd
            row = evaluate(data,d)
            for m in summary:
                radius = (bounds['a_'+m]*da/2 + abs(row['d_'+m])*dd/2
                          + bounds['dd_'+m]*dd*dd/8 + NUMERIC_MARGIN)
                low, high = row['F_'+m]-radius, row['F_'+m]+radius
                s = summary[m]
                s['lower'], s['upper'] = min(s['lower'],low), max(s['upper'],high)
                if low <= target+TOL['2b'] and high >= target-TOL['2b']:
                    s['unresolved_cells'] += 1
    for s in summary.values():
        s['excluded'] = s['unresolved_cells']==0
        s['margin_above_window'] = s['lower']-target-TOL['2b']
    return dict(T=100, a_interval=[a_lo,a_hi], delay_interval=DELAY,
                grid=[NA,ND], derivative_bounds=bounds, metrics=summary,
                scope='discrete spectral quadrature; convergence checked separately')


def run(output):
    refs = reference_values()
    mono = monotone_proof(.3)
    if not all(r['strictly'] for r in mono):
        raise ArithmeticError('loss monotonicity')
    large = exclude_large_decay()
    intervals = loss_intervals()
    lo, hi = intervals['a_lo'], intervals['a_hi']
    if not 0 < lo < hi < .3:
        raise ArithmeticError('empty or unexpected loss interval')
    configs = [('main',1.,0.), ('loss_zero',.25,0.),
               ('common_diagnostic',(lo+hi)/2,sum(PEAK_DELAY)/2)]
    comparisons, states = [], []
    fine_diff = {k:0. for k in ('F_branch','F_cond','F_unconditional','Ps')}
    for name,a,d in configs:
        for T in TIMES:
            row = evaluate(kernel(a,T),d,True)
            finer = evaluate(kernel(a,T,8192,16,64.),d)
            states.append(dict(case=name,a=a,d=d,T=T,**row))
            for k in fine_diff:
                fine_diff[k] = max(fine_diff[k],abs(row[k]-finer[k]))
            for metric in ('F_branch','F_cond','F_unconditional'):
                paper = refs['2b',str(T)]
                comparisons.append(dict(case=name,figure='2b',x=T,a=a,d=d,
                    metric=metric,paper=paper,value=row[metric],delta=row[metric]-paper,
                    tolerance=TOL['2b'],within=abs(row[metric]-paper)<=TOL['2b'],
                    primary=metric!='F_unconditional'))
        for g in range(2,7):
            value = loss_ps(a,120,g,1.)
            paper = refs['2c',str(g)]
            comparisons.append(dict(case=name,figure='2c',x=g,a=a,d=d,metric='Ps',
                paper=paper,value=value,delta=value-paper,tolerance=TOL['2c'],
                within=abs(value-paper)<=TOL['2c'],primary=True))
        value = loss_ps(a,120,*LAB)/4
        comparisons.append(dict(case=name,figure='text',x='lab',a=a,d=d,metric='Pe',
            paper=PAPER_PE,value=value,delta=value-PAPER_PE,tolerance=TOL['Pe'],
            within=abs(value-PAPER_PE)<=TOL['Pe'],primary=True))
    coarse_cover = cover(lo,hi)
    fine_cover = cover(lo,hi,samples=8192,padding=16,cutoff=64.)
    cover_diff = max(abs(coarse_cover['metrics'][m][k]-fine_cover['metrics'][m][k])
                     for m in ('branch','cond') for k in ('lower','upper'))
    if max(*fine_diff.values(),cover_diff)>1e-6:
        raise ArithmeticError('spectral convergence failed')
    result = dict(source='https://arxiv.org/pdf/quant-ph/0309187v1#page=3',
        paper_reproduced=False,main=dict(a=1.,d=0.), tolerances=TOL,
        delay_peak_hypothesis=PEAK_DELAY,loss_feasible_intervals=intervals,
        monotonicity=mono,excluded_large_a=large,continuous_cover=coarse_cover,
        fine_cover=fine_cover,max_fine_differences=fine_diff,cover_difference=cover_diff,
        reference_sha256=hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
        states=states,comparison=comparisons)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n',
                      encoding='utf-8')
    with output.with_name('comparison.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(comparisons[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
    print(json.dumps(dict(loss_a=[lo,hi],cover=coarse_cover,
                          convergence=fine_diff,cover_difference=cover_diff)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    run(parser.parse_args().output)
