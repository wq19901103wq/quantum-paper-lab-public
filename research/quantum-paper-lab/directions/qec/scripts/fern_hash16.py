"""Fern & Whaley p. 7. Entropy of the 5 in 16 code at the two-Pauli hashing point."""
import argparse
import csv
from functools import lru_cache
import json
import math
from pathlib import Path

import fern_two_pauli as two

LIMIT = .9990331
GRID = (0.,1e-8,1e-7,1e-6,1e-5,1e-4,1e-3)


def entropy(values):
    return -math.fsum(p*math.log2(p) for p in values if p>0)


def hashing(y, gap):
    """Hold pY and pX-pZ fixed, find the low-noise root of physical H=1."""
    def channel(z):
        return (1-2*z-y-gap,z+gap,y,z)
    lo,hi=0.,.2
    if y<0 or gap<0 or min(channel(hi))<0 or not entropy(channel(lo))<1<entropy(channel(hi)):
        raise ValueError('invalid noise or root bracket')
    for _ in range(55):
        mid=(lo+hi)/2
        if entropy(channel(mid))<1:
            lo=mid
        else:
            hi=mid
    return channel((lo+hi)/2)


def classes(probs):
    """Joint masses of minimum bit weight and actual phase, with conditional bit bias."""
    pi,px,py,pz=probs
    def branch(k,phase):
        mass=(pi+pz)**(5-k)*(px+py)**k
        contrast=(pi-pz)**(5-k)*(px-py)**k
        return (mass+(-1)**phase*contrast)/2
    rows=[]
    for k in (0,1,2):
        for phase in (0,1):
            a,b=branch(k,phase),branch(5-k,phase)
            rows.append((math.comb(5,k)*(a+b),(a-b)/(a+b)))
    return rows


@lru_cache(maxsize=4)
def patterns(m):
    """Multinomial coefficients for all compositions into six labelled classes."""
    def split(n,k):
        if k==1:
            yield (n,),1
        else:
            for i in range(n+1):
                for rest, mult in split(n-i,k-1):
                    yield (i,)+rest, math.comb(n,i)*mult
    return list(split(m,6))


def logical(probs,m=16):
    # Given the phase syndrome, the actual string and its complement are the
    # only two possibilities. Average the conditional parity entropy over
    # actual strings, without counting the complementary string a second time.
    groups=classes(probs)
    tables=[[(p**i,groups[j^1][0]**i,bias**i) for i in range(m+1)]
            for j,(p,bias) in enumerate(groups)]
    terms=[]
    for counts,mult in patterns(m):
        prob=other=bias=1.
        for tab,i in zip(tables,counts):
            a,b,r=tab[i]
            prob*=a
            other*=b
            bias*=r
        hz=entropy([prob/(prob+other),other/(prob+other)])
        hx=entropy([(1+bias)/2,(1-bias)/2])
        terms.append((mult*prob,mult*prob*hz,mult*prob*hx))
    weight,phase,bit=(math.fsum(x) for x in zip(*terms))
    if abs(weight-1)>2e-13:
        raise ArithmeticError('incomplete probability mass')
    return phase,bit


def row(y,gap):
    noise=hashing(y,gap)
    phase,bit=logical(noise)
    total=phase+bit
    return dict(py=y,px_minus_pz=gap,px=noise[1],pz=noise[3],physical=entropy(noise),
                phase=phase,bit_given_phase=bit,logical=total,paper_bound=LIMIT,
                excess=total-LIMIT,at_most=total<=LIMIT,below_one=total<1,
                difference_from_hashing=total-1)


def calculate():
    rows=[row(y,gap) for y in GRID for gap in GRID]
    center=rows[0]
    check=1+two.logical_residual(16,center['px'])
    if abs(center['logical']-check)>2e-12:
        raise ArithmeticError('Fourier check failed')
    return dict(paper_reproduced=False,center=center,center_fourier=check,
                center_rounds_to_bound=abs(center['excess'])<=5e-8,
                patterns=len(patterns(16)),compared=len(rows),
                at_most=sum(r['at_most'] for r in rows),
                below_one=sum(r['below_one'] for r in rows),
                max_logical=max(rows,key=lambda r:r['logical']),comparisons=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    path=parser.parse_args().output
    result=calculate()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with path.with_name('comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result['center']),lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
