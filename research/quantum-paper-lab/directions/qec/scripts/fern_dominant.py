"""Fern & Whaley, Table I. Compare the named codes and separate order diagnostics."""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction
import itertools
import json
import math
from pathlib import Path

from fern_adaptive import enumerate_joint, increments

TOLERANCE = D('5e-9')  # percentage points
EPS = D('1e-6')
PAPER = {'perfect': ('49.62410483','49.64614794','49.66961046'),
         '5_in_5': ('49.62410483','49.64614908','49.66961385')}


def channel(p):
    """Use I, X, Y, Z order at each public interface."""
    return 1-p-2*EPS,p,EPS,EPS


def swap(row):
    i,x,y,z = row
    return i,z,y,x


def repeat(row,n):
    """One joint vector per weight, combining complementary bit patterns."""
    i,x,y,z = row
    if n%2==0 or n<1:
        raise ValueError('odd positive length required')
    def parity(k):
        total = (i+z)**(n-k)*(x+y)**k
        diff = ((i-z)**(n-k) if k<n else 1)*((x-y)**k if k else 1)
        return (total+diff)/2,(total-diff)/2
    for k in range(n//2+1):
        a,b = parity(k)
        c,d = parity(n-k)
        yield tuple(math.comb(n,k)*v for v in (a,c,d,b))


def inner_rows(p,code):
    if code=='F':
        # Use common integer weights before grouping cyclically equal syndromes.
        scale = 10**max(6,-p.as_tuple().exponent)
        x,e = int(p*scale),scale//10**6
        raw = enumerate_joint('five',(scale-x-2*e,x,e,e))
        return [tuple(D(w)/scale**5 for w in row) for row in raw]
    if code=='B':
        return list(repeat(channel(p),5))
    if code=='P':
        return [swap(v) for v in repeat(swap(channel(p)),5)]
    raise ValueError(code)


def outer_rows(inner,code):
    """Group exactly identical rows, then exploit cyclic rotations of five positions."""
    counts = Counter(map(tuple,inner))
    joint = [tuple(n*v for v in row) for row,n in counts.items()]
    if code=='F':
        steps = increments('five')
    elif code in ('B','P'):
        # Repetition syndrome compares the last four bits to the first.
        steps = [(61,2)]+[(4<<j,2) for j in range(4)]
        if code=='P':
            steps = [(1, (x & ~3) | 2) for x,_ in steps]
    else:
        raise ValueError(code)
    for word in itertools.product(range(len(joint)),repeat=5):
        if any(word[j:]+word[:j]<word for j in range(1,5)):
            continue
        copies = 1 if len(set(word))==1 else 5
        a = [D(copies)]+[D(0)]*63
        for label,(dx,dz) in zip(word,steps,strict=True):
            i,x,y,z = joint[label]
            a = [i*w+x*a[j^dx]+y*a[j^dx^dz]+z*a[j^dz] for j,w in enumerate(a)]
        for j in range(0,64,4):
            yield a[j],a[j+1],a[j+3],a[j+2]


def information(rows):
    """1-H in nats for normalized joint masses, retaining all syndrome labels."""
    total,value = D(0),D(0)
    for row in rows:
        mass = sum(row)
        total += mass
        value += sum(w*(2*w/mass).ln() for w in row if w)
    if abs(total-1)>D('1e-36'):
        raise ArithmeticError('syndrome weight lost')
    return value


def rate(code,p):
    if code=='I':
        return information([channel(p)])
    if code=='BB':
        return information(repeat(channel(p),25))
    if len(code) not in (1,2):
        raise ValueError('explicit enumeration supports only one or two layers')
    inner = inner_rows(p,code[0])
    return information(inner if len(code)==1 else outer_rows(inner,code[1]))


def root(code):
    """Bracket the low branch then refine. Validate signs on both sides of the estimate."""
    lo,hi = D('.48'),D('.498')
    flo,fhi = rate(code,lo),rate(code,hi)
    if not flo>0>fhi:
        raise ArithmeticError('root not bracketed')
    last = 0
    for _ in range(70):
        p = (lo*fhi-hi*flo)/(fhi-flo)
        val = rate(code,p)
        if abs(val)<D('1e-30') or hi-lo<D('1e-17'):
            break
        if val>0:
            lo,flo = p,val
            if last==1:
                fhi /= 2
            last = 1
        else:
            hi,fhi = p,val
            if last==-1:
                flo /= 2
            last = -1
    radius = D('1e-15')
    low,high = rate(code,p-radius),rate(code,p+radius)
    if not low>0>high:
        raise ArithmeticError(('root sign check failed',code,p,low,high))
    return dict(percent=str(p*100),radius_pp=str(100*radius),below_nats=str(low),above_nats=str(high))


def phase_bound(error,upper):
    """BPBP phase entropy for homogeneous Z noise. Enclose in bits, keeping Z syndromes."""
    # B: parity of five Z bits. P: compare five parities to the first.
    q = (1-(1-2*error)**5)/2
    classes = [(math.comb(5,k)*q**k*(1-q)**(5-k),math.comb(5,k)*q**(5-k)*(1-q)**k)
               for k in range(3)]
    def words(size):
        for ids in itertools.combinations_with_replacement(range(size),5):
            yield ids,120//math.prod(math.factorial(ids.count(i)) for i in set(ids))
    # Second B: parity of five flagged bits. Every unordered type retains both masses.
    pairs = []
    for ids,copies in words(3):
        even,odd = Fraction(copies),Fraction(0)
        for i in ids:
            x,y = classes[i]
            even,odd = even*x+odd*y,odd*x+even*y
        pairs.append((even,odd))
    if sum(x+y for x,y in pairs)!=1:
        raise ArithmeticError('missing probability')
    # The entropy contribution is increasing in both joint masses. Round outwards.
    scale = 10**65
    pairs = [tuple((v.numerator*scale+upper*(v.denominator-1))//v.denominator
                   for v in pair) for pair in pairs]
    # Final P: retain each complementary pair once. For 0<l<=h, d = bitlen(h)-bitlen(l).
    # The entropy contribution lies between l*max(2,d) and l*(d+4) bits.
    total = 0
    for ids,copies in words(len(pairs)):
        states = [pairs[ids[0]]]
        for i in ids[1:]:
            x,y = pairs[i]
            states = [v for a,b in states for v in ((a*x,b*y),(a*y,b*x))]
        for a,b in states:
            l,h = (a,b) if a<=b else (b,a)
            d = h.bit_length()-l.bit_length()
            total += copies*l*(d+4 if upper else max(2,d))
    return Fraction(total,scale**5)


def bit_moment(p,reveal):
    """Bound the squared logical X bias, with or without every physical Z known."""
    e = Fraction(1,10**6)
    moment = (1-2*p-2*e)**2
    if reveal:
        moment /= 1-2*e
    for _ in range(2):
        moment = 5*moment if reveal else 5*moment/(1+4*moment)
        moment **= 5
    return moment


def two_level_exclusion():
    """Cover the 625-bit code by two sign tests using rational inequalities."""
    left,right = Fraction(483,1000),Fraction(4842,10000)
    e = Fraction(1,10**6)
    small = Fraction(19,10**7)
    if small>min(e/(1-right-e),e/(right+e)):
        raise ArithmeticError('invalid conditional Z comparison')
    low_x,high_z = bit_moment(left,False)/2,phase_bound(2*e,True)
    high_x,low_z = bit_moment(right,True),phase_bound(small,False)
    if not low_x>high_z or not high_x<low_z:
        raise ArithmeticError(('inconclusive BPBP interval',*map(float,(low_x,high_z,high_x,low_z))))
    return dict(percent_lower=str(D(100*left.numerator)/left.denominator),
                percent_upper=str(D(100*right.numerator)/right.denominator),
                lower_p=dict(bit_deficit_lower=float(low_x),phase_entropy_upper=float(high_z)),
                upper_p=dict(bit_deficit_upper=float(high_x),phase_entropy_lower=float(low_z)))


def calculate():
    with localcontext() as ctx:
        ctx.prec = 52
        roots = {code:root(code) for code in ('I','F','FF','B','P','BP','PB','BB','BF')}
        bound = two_level_exclusion()
        rows = []
        for column,level,code,main in (
            ('perfect',0,'I',True),('perfect',1,'F',True),('perfect',2,'FF',True),
            ('5_in_5',0,'I',True),('5_in_5',1,'BP',True),('5_in_5',2,'BPBP',True),
            ('5_in_5',1,'B',False),('5_in_5',1,'P',False),('5_in_5',1,'PB',False),
            ('5_in_5',2,'BB',False),('5_in_5',2,'BF',False)):
            ref = D(PAPER[column][level])
            is_bound = code=='BPBP'
            val = D(bound['percent_upper'] if is_bound else roots[code]['percent'])
            gap = val-ref
            if not is_bound and abs(abs(gap)-TOLERANCE)<=D(roots[code]['radius_pp']):
                raise ArithmeticError('comparison inconclusive')
            rows.append(dict(column=column,level=level,primary=main,code=code,paper_percent=str(ref),
                             relation='<' if is_bound else 'estimate',local_percent=str(val),
                             delta_pp=str(gap),lower_percent=bound['percent_lower'] if is_bound else None,
                             lower_delta_pp=str(D(bound['percent_lower'])-ref) if is_bound else None,
                             within=not is_bound and abs(gap)<=TOLERANCE))
        return dict(paper='arXiv:0708.1597v3',table='I',paper_reproduced=False,
                    tolerance_pp=str(TOLERANCE),precision=ctx.prec,roots=roots,BPBP=bound,
                    passed_cells=sum(r['primary'] and r['within'] for r in rows),comparisons=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    out = ap.parse_args().output
    data = calculate()
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    with out.with_name('comparison.csv').open('w',newline='') as f:
        rows = data['comparisons']
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    main()
