"""Fern et al. V.D.2: resolve the fourth-order shift of a seven-qubit CSS row."""
import argparse
import csv
from decimal import Decimal as D, localcontext
import json
from pathlib import Path

from fern_row import decimal_step

GRID = tuple(map(D, ('0.07','0.05','0.01','0.002','0.001','0.0005','0.0001','0.00001','0.000001')))
PRINTED = D('6.14726')


def constants():
    xc = ((D(57).sqrt()-3)/6).sqrt()
    k = 7*(1-xc**2)
    return xc,63*xc**3/(4*k),-63*xc/(2*k)


def initial(xc, e, c):
    a = xc+c*e**4
    if a.copy_abs()+D(3).sqrt()*e>1:
        raise ValueError('not a realizable X row')
    return a,e,e,e


def boundary(xc, e, depth):
    """Solve a_depth(C)-xc=0 in the preselected interval."""
    def margin(c):
        row=initial(xc,e,c)
        for _ in range(depth):
            row=decimal_step(row)
        return row[0]-xc
    lo,hi=D(5),D(7)
    if not margin(lo)<0<margin(hi):
        raise ArithmeticError('missing crossing')
    for _ in range(140):
        mid=(lo+hi)/2
        if margin(mid)>0:
            hi=mid
        else:
            lo=mid
    return (lo+hi)/2


def outcome(xc,e,c):
    row=initial(xc,e,c)
    for level in range(1,321):
        row=decimal_step(row)
        if max(map(abs,row[1:]))<=D('1e-12'):
            for target in (0,1):
                if abs(row[0]-target)<=D('1e-12'):
                    return target,level
    raise ArithmeticError('undecided convergence')


def sweep(precision):
    with localcontext() as ctx:
        ctx.prec=precision
        xc,c4,c6=constants()
        prev=None
        rows=[]
        for e in GRID:
            c=boundary(xc,e,6)
            other=boundary(xc,e,8)
            shift=c*e**4
            power=None
            if prev:
                power=(prev[1]/shift).ln()/(prev[0]/e).ln()
            prev=e,shift
            r=dict(epsilon=str(e),offset=str(shift),coefficient=str(c),
                   coefficient_minus_printed=str(c-PRINTED),coefficient_minus_formula=str(c-c4),
                   next_coefficient=str((c-c4)/e**2),depth_difference=str(other-c),
                   exponent=str(power) if power else None)
            for name,v in [('below',c-D('1e-10')),('above',c+D('1e-10')),
                           ('printed',PRINTED),('seven',D(7))]:
                r[name],r[name+'_level']=outcome(xc,e,v)
            rows.append(r)
        return rows


def calculate():
    main,check=sweep(80),sweep(100)
    with localcontext() as ctx:
        ctx.prec=80
        xc,c4,c6=constants()
        for r,s in zip(main,check,strict=True):
            r['precision_difference']=str(D(r['coefficient'])-D(s['coefficient']))
            if any(abs(D(r[k]))>D('1e-14') for k in ('depth_difference','precision_difference')):
                raise ArithmeticError('unstable threshold')
            for key in ('below','above','printed','seven'):
                if (r[key],r[key+'_level'])!=(s[key],s[key+'_level']):
                    raise ArithmeticError('unstable iteration')
            if (r['below'],r['above'])!=(0,1):
                raise ArithmeticError('sides do not separate')
        last=main[-1]
        return dict(paper_reproduced=False,xc=str(xc),formula=str(c4),printed=str(PRINTED),
                    next_term=str(c6),power_pass=abs(D(last['exponent'])-4)<=D('1e-8'),
                    formula_pass=abs(D(last['coefficient_minus_formula']))<=D('1e-8'),
                    printed_pass=abs(D(last['coefficient_minus_printed']))<=D('5e-6'),
                    comparisons=main)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    dest=parser.parse_args().output
    result=calculate()
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,indent=2)+'\n')
    with dest.with_name('comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result['comparisons'][0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
