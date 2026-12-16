"""Fern & Whaley Table IV: exclude arbitrary longer phase-flip codes, including odd lengths."""
import argparse
import csv
from fractions import Fraction as F
import json
from math import isqrt
from pathlib import Path

from smith_outer import CASES, ROOT, SCALE, bit_bounds, channels_exact, fixed, phase_bounds

TOLERANCE = F(5,10**9)  # percentage points per Pauli
# First length treated by the central weight bound, final series size near the root.
PLAN = {1:(160,128), 2:(120,512), 4:(600,16384), 6:(2000,8192), 7:(5200,128), 8:(5800,8192)}


def floor_sqrt(x):
    """Integer lower bound in units of 1/SCALE."""
    return isqrt(x.numerator*SCALE**2//x.denominator)


def exclude_tail(ch, first):
    """Use both middle weights for an odd number of informative positions."""
    t,u,d0,d1,others = ch
    a = fixed(d0**2/t+d1**2/u+sum(p*z*z for p,z in others),True)
    b = fixed(1-t-u,False)+floor_sqrt(4*t*u)
    c = floor_sqrt(u/t)
    # Ratio of the upper phase information to the lower bit entropy in bits.
    lhs = SCALE*(first+1)*a**first
    rhs = c*b**first
    if not (0<c<=SCALE and 0<a<b and lhs<rhs and (first+2)*a<(first+1)*b):
        raise ArithmeticError('tail inequality not established')
    return dict(first=first, A_upper_scaled=str(a), B_lower_scaled=str(b), c_lower_scaled=str(c),
                ratio_approx=lhs/rhs, next_factor_approx=(first+2)*a/((first+1)*b))


def interval(ch,m,terms):
    """Per-block coherent information at a single length, in 1e-90 nats."""
    x = {h:v for j,h,v in bit_bounds(*ch[:2],m,limit=m) if j==m}
    z = {h:v for j,h,v in phase_bounds(ch,m,terms) if j==m}
    return z[0]-x[1],z[1]-x[0]


def finite(ch,first,winner,terms):
    """Keep one conservative upper bound for every competitor, refining only unresolved ones."""
    stop = first-1
    band = max(winner,32)
    x = {j:v for j,h,v in bit_bounds(*ch[:2],stop,limit=band) if not h}
    bounds = {j:v-x[j] for j,h,v in phase_bounds(ch,stop,128) if h and j!=winner}
    undecided = [j for j,v in bounds.items() if v>=0]
    if undecided:
        limit = max(undecided)
        for j,h,v in phase_bounds(ch,limit,512):
            if h and j in undecided:
                bounds[j] = v-x[j]
    if len(bounds)!=first-2 or max(bounds.values())>=0:
        raise ArithmeticError(('inconclusive outer lengths',[j for j,v in bounds.items() if v>=0]))
    low,high = interval(ch,winner,terms)
    if not 0<low<=high:
        raise ArithmeticError('winner has no positive lower bound')
    hardest = max(bounds,key=bounds.get)
    return dict(band=band, negative_count=len(bounds), refined_with_512=undecided,
                largest_upper_at=hardest, largest_upper_scaled=str(bounds[hardest]),
                winner_interval_scaled=[str(low),str(high)],
                adjacent_upper_scaled={str(j):str(bounds[j]) for j in (winner-1,winner+1) if j in bounds})


def check_new(n,m,paper):
    first,terms = PLAN[n]
    # The input archive uses percentage points per Pauli. The moment routine takes total probability.
    left,right = [3*(paper+sign*TOLERANCE)/100 for sign in (-1,1)]
    ch = channels_exact(n,left)
    tail = exclude_tail(ch,first)
    evidence = finite(ch,first,m,terms)
    a,b = interval(channels_exact(n,right),m,terms)
    if not a<=b<0:
        raise ArithmeticError('upper endpoint fails to bound the threshold')
    return dict(inner=n,outer=m,source='Table IV endpoints',lower_total_p=str(left),
                upper_total_p=str(right),winner_terms=terms,finite=evidence,tail=tail,
                upper_endpoint_interval_scaled=[str(a),str(b)])


def reuse(n,m,paper,reported):
    """Verify the recorded signs and that the earlier total-probability bracket implies this row."""
    [c] = [v for v in reported['certificates'] if v['inner']==n]
    [r] = [v for v in reported['root_intervals'] if (v['inner'],v['outer'])==(n,m)]
    gap = abs(F(str(r['total_p']))*100/3-paper)+F(str(r['radius']))*100/3
    values = list(map(int,c['upper_nats_scaled']))
    tail = c['tail']
    a,b,k = (int(tail[key]) for key in ('A_upper_scaled','B_lower_scaled','abs_C_upper_scaled'))
    start = tail['first']
    if not (reported['scale_digits']==90 and c['outer']==m and gap<TOLERANCE
            and (n,m,c['total_p'],start) in CASES and 0<F(str(r['radius']))
            and F(c['total_p'])<F(str(r['total_p']))-F(str(r['radius']))
            and int(c['positive_interval_scaled'][1])==values[m-1]
            and int(r['lower_p_info_min_scaled'])>0>int(r['upper_p_info_max_scaled'])
            and int(c['positive_interval_scaled'][0])>0
            and [j for j,v in enumerate(values,1) if v>=0]==[m] and len(values)==start-1
            and 0<=4*k<=b and 0<a<b and 8*(start+1)*a**start<3*b**start
            and (start+2)*a<(start+1)*b):
        raise ValueError('earlier result does not establish this row')
    return dict(inner=n,outer=m,source='Smith and Smolin Fig. 2, archived bounds',
                lower_total_p=c['total_p'],max_error_pp=str(gap),
                finite=dict(negative_count=len(values)-1),tail=tail)


def calculate():
    """Use archived Table IV threshold estimates, with independent sign checks on the selection."""
    with (ROOT/'fern-optimal-20261217/comparison.csv').open(newline='') as f:
        baseline,*table = list(csv.DictReader(f))
    if baseline['method']!='direct_hashing' or [int(r['n1']) for r in table]!=list(range(1,9)):
        raise ValueError('unexpected source table')
    previous = json.loads((ROOT/'smith-outer-20261217/metrics.json').read_text())
    certificates,rows = [],[]
    for row in table:
        n,m = int(row['n1']),int(row['scan_best_n2'])
        if row['calculated_percent']!=row['scan_best_percent']:
            raise ValueError('archived winner differs from the tabulated candidate')
        paper = F(row['paper_percent'])
        local = F(row['calculated_percent'])
        check = (check_new(n,m,paper) if n in PLAN else reuse(n,m,paper,previous))
        certificates.append(check)
        rows.append(dict(n1=n,paper_n2=int(row['n2']),best_n2=check['outer'],paper_percent=float(paper),
                         local_percent=float(local),delta_pp=float(local-paper),
                         tolerance_pp=float(TOLERANCE),within=abs(local-paper)<=TOLERANCE,
                         finite_others=check['finite']['negative_count'],
                         tail_from=check['tail']['first'],reused=n not in PLAN))
    return dict(paper='arXiv:0708.1597v3',paper_reproduced=False,
                scope='Table IV only, all positive integer phase-flip lengths for each given inner code',
                finite_scale_digits=90,table_rows_within=sum(r['within'] for r in rows),
                new_finite_checks=sum(r['finite_others']+1 for r in rows if not r['reused']),
                comparison_basis='zero-rate threshold, no postselection',
                baseline=dict(paper_percent=float(baseline['paper_percent']),
                              local_percent=float(baseline['calculated_percent']),
                              delta_pp=float(baseline['delta_percentage_points']),
                              within=abs(F(baseline['delta_percentage_points']))<=TOLERANCE),
                comparisons=rows,certificates=certificates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    output = parser.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with output.with_name('comparison.csv').open('w',newline='') as f:
        rows = result['comparisons']
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
