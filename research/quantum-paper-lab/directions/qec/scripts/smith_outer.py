"""Smith and Smolin Fig. 2: compare the two inner codes over all outer lengths."""
import argparse
import csv
from decimal import Decimal, localcontext
from fractions import Fraction as F
import itertools
import json
import math
from pathlib import Path

from fern_optimal import threshold

ROOT = Path(__file__).resolve().parents[1]/'results'
SCALE = 10**90
CASES = [(3,19,'0.1908569',650), (5,51,'0.19120146',2000)]


def channels_exact(n, total):
    """Rational version of fern_depolarizing.inner_channels; keep zero contrasts exact."""
    q = F(total)/3
    def mass(k):
        return (1-2*q)**(n-k)*(2*q)**k
    s, v, c = mass(0), mass(n), (1-4*q)**n
    groups = []
    for j in range(1,n):
        a, b = mass(j), mass(n-j)
        groups.append((math.comb(n-1,j)*(a+b),(a-b)/(a+b)))
    return (s+v+c)/2,(s+v-c)/2,(s-v+c)/2,(s-v-c)/2,groups


def fixed(x, upper):
    """Directed rounding to a multiple of 1/SCALE, stored as an integer."""
    return (x.numerator*SCALE + (x.denominator-1 if upper else 0))//x.denominator


def log_bounds(x):
    """Enclose natural log of a positive rational with integer arguments."""
    with localcontext() as ctx:
        ctx.prec = 115
        a, b = Decimal(x.numerator).ln(), Decimal(x.denominator).ln()
        if not (0 <= a < 100000 and 0 <= b < 100000):
            raise ValueError('logarithms outside precision budget')
        # Decimal.ln rounds to nearest. Each log and their difference has
        # error below 1e-109. Allow a full 1e-90 on each side before use.
        v = F(a-b)
    return fixed(v,False)-1, fixed(v,True)+1


def entropy_weights(t, u, limit):
    """Combine opposite displacements. For d>0 the lighter mass is (u/t)^d times the heavier."""
    weights = [log_bounds(F(2))]
    r = F(1)
    for _ in range(limit):
        r *= u/t
        a, b = log_bounds(1+r), log_bounds(1+1/r)
        weights.append(tuple(a[h]+(r.numerator*b[h]+h*(r.denominator-1))//r.denominator
                             for h in (0,1)))
    if any(not 0 < a <= b for a,b in weights):
        raise ArithmeticError('check precision before using positive entropy weights')
    return weights


def bit_bounds(t, u, maximum, limit=64):
    """Bounds in nats on H(X|S) for each m. Beyond the band, only the lower bound is used."""
    limit = min(limit,maximum)
    weights = entropy_weights(t,u,limit)
    for h in (0,1):
        a,b,c = (fixed(v,h) for v in (t,u,1-t-u))
        row = [SCALE]+[0]*(limit+1)
        for m in range(1,(limit if h else maximum)+1):
            # D changes by +1, -1, or 0 with probabilities t, u, w.
            # P(-1)=P(1)*u/t. Paths leaving the band are dropped, never reflected.
            new = [(c*row[0]+2*b*row[1]+h*(SCALE-1))//SCALE]
            new.extend((a*row[j-1]+c*row[j]+b*row[j+1]+h*(SCALE-1))//SCALE
                       for j in range(1,limit+1))
            row = new+[0]
            total = sum(p*v[h] for p,v in zip(new,weights,strict=True))
            yield m,h,(total+h*(SCALE-1))//SCALE


def phase_bounds(channels, maximum, terms):
    """Enclose ln(2)-H(Z|X,S) by even moments. Upper tail uses monotonicity."""
    t,u,d0,d1,others = channels
    groups = [(t,d0/t),(u,d1/u),*others]
    if sum(mass for mass,_ in groups)!=1 or any(abs(z)>1 for _,z in groups):
        raise ValueError('invalid conditional channel')
    for h in (0,1):
        off = h*(SCALE-1)
        masses = [fixed(a,h) for a,_ in groups]
        bases = [fixed(z*z,h) for _,z in groups]
        powers = [SCALE]*len(groups)
        moments = []
        for _ in range(terms):
            powers = [(v*b+off)//SCALE for v,b in zip(powers,bases)]
            moments.append((sum(a*v for a,v in zip(masses,powers))+off)//SCALE)
        coeffs = [2*j*(2*j-1) for j in range(1,terms+1)]
        current = moments[:]
        for m in range(1,maximum+1):
            value = sum((v+h*(d-1))//d for v,d in zip(current,coeffs))
            if h:
                den = 2*(2*terms-1)
                value += (current[-1]+den-1)//den
            yield m,h,value
            current = [(v*b+off)//SCALE for v,b in zip(current,moments)]


def enclose(n, total, maximum, terms=256):
    """Return per-block coherent information intervals in units of 1e-90 nats."""
    channels = channels_exact(n,total)
    t,u = channels[:2]
    if not (isinstance(t,F) and 0<u<t and t+u<1):
        raise ValueError('unexpected informative branches')
    x = {(m,h):v for m,h,v in bit_bounds(t,u,maximum)}
    z = {(m,h):v for m,h,v in phase_bounds(channels,maximum,terms)}
    # Entropy is at most ln(2) < 1 nat, including when paths were dropped.
    return [(z[m,0]-x.get((m,1),SCALE), z[m,1]-x[m,0]) for m in range(1,maximum+1)]


def tail(n, total, start):
    """Sufficient condition from central ambiguous words, checked by integer comparisons."""
    t,u,d0,d1,others = channels_exact(n,total)
    w = 1-t-u
    a = d0*d0/t + d1*d1/u + sum(p*x*x for p,x in others)
    sq = 4*t*u*SCALE**2
    r = math.isqrt(sq.numerator//sq.denominator)
    b = fixed(w,False)+r
    c = max(abs(fixed(w,False)-r-1),abs(fixed(w,True)-r))
    au = fixed(a,True)
    if b<=0 or 4*c>b or (start+2)*au >= (start+1)*b:
        raise ArithmeticError('central-word bound does not decrease')
    top, bottom = 8*(start+1)*au**start, 3*b**start
    if top >= bottom:
        raise ArithmeticError('first tail length not excluded')
    return dict(first=start, A=float(a), B_lower_scaled=str(b), A_upper_scaled=str(au),
                abs_C_upper_scaled=str(c), abs_C_over_B_approx=c/b, ratio_approx=top/bottom,
                step_ratio_approx=(start+2)*au/((start+1)*b))


def certificate(n, winner, total, start):
    bounds = enclose(n,total,start-1)
    losers = [(hi,m) for m,(_,hi) in enumerate(bounds,1) if m!=winner]
    nearest, pos = max(losers)
    low,high = bounds[winner-1]
    if not (low>0>nearest and all(a<=b for a,b in bounds)):
        raise ArithmeticError((n,low/SCALE,nearest/SCALE,pos))
    return dict(inner=n, outer=winner, total_p=total, finite_count=len(bounds),
                positive_interval_scaled=[str(low),str(high)],
                positive_interval_approx_nats=[low/SCALE,high/SCALE],
                largest_other_upper_scaled=str(nearest), largest_other_upper_at=pos,
                negative_count=len(losers), tail=tail(n,total,start),
                upper_nats_scaled=[str(b) for _,b in bounds])


def root_intervals():
    """Verify signs near the archived roots, in total probability units."""
    old = json.loads((ROOT/'fern-smoothing-20261217/metrics.json').read_text())
    archived = old['curves']['2']['controls']
    roots = [(3,19,3*threshold(3,19))]
    roots.extend((5,x['m'],3*x['threshold']) for x in archived if 16<=x['m']<=52)
    if [m for _,m,_ in roots[1:]]!=list(range(16,53)):
        raise ValueError('missing length')
    out = []
    for n,m,p in roots:
        # The floating-point root only proposes a bracket. Check both sides.
        center = F(str(p))
        radius = F(1,10**12)
        terms = 4096 if n==5 and m<21 else 1024 if m<30 else 256
        low = enclose(n,center-radius,m,terms)[-1][0]
        high = enclose(n,center+radius,m,terms)[-1][1]
        if not low>0>high:
            raise ArithmeticError(('root not enclosed',n,m,low/SCALE,high/SCALE))
        out.append(dict(inner=n,outer=m,total_p=p,radius=float(radius),moments=terms,
                        lower_p_info_min_scaled=str(low),upper_p_info_max_scaled=str(high)))
    return out


# MATLAB ConCatFigureFinal.eps. PostScript MP stores the steps in reverse order.
TICKS = [3555,3194,2832,2471,2109,1748,1386,1025,663,301]
VERTICES = {
    3: list(itertools.accumulate([1874,166,-75,-143,-168,-171,-162,-145,-129,-111,
                                  -93,-78,-62,-50,-37,-27,-18,-9,-2,5,10,15,19,23,27,29,32,34])),
    5: list(itertools.accumulate([1466,-125,-96,-80,-71,-64,-61,-57,-55,-53,-51,-49,-48,-45,-44,-43])),
}
LINES = {'hashing':3393, 'single_5':1458, '5_in_5_baseline':1097}


def calibration(points):
    """All feasible slopes b for |a-b*x-y|<=1/2, by eliminating a."""
    lo,hi = F(0),F(1000)
    for (x,y),(z,v) in itertools.combinations(sorted(points),2):
        if z==x:
            if abs(y-v)>1:
                return None
            continue
        lo = max(lo,(y-v-1)/(z-x))
        hi = min(hi,(y-v+1)/(z-x))
        if lo>hi:
            return None
    b = (lo+hi)/2
    mid = [y+b*x for x,y in points]
    a = (max(mid)+min(mid))/2
    err = max(abs(a-y) for y in mid)
    return dict(slope_range=[float(lo),float(hi)], intercept=float(a), slope=float(b),
                max_eps_error=float(err))


def drawing(rows):
    """Post-hoc rounding hypotheses. The admissible positions come from EPS, not the PDF."""
    def x(p):
        return (p-F('0.1892'))*5000
    points = [(F(i),y) for i,y in enumerate(TICKS)]
    points.extend((x(F(rows[f'{n}_in_{m}']['calculated'])),y)
                  for n,ys in VERTICES.items() for m,y in enumerate(ys,1))
    tests = {}
    for digits in [None,*range(10)]:
        extra = []
        for name,y in LINES.items():
            p = F(rows[name]['calculated'])
            extra.append((x(p if digits is None else round(p,digits)),y))
        tests['raw' if digits is None else str(digits)] = calibration(points+extra)
        if digits==5:
            raw_hash = calibration(points+[(x(F(rows['hashing']['calculated'])),LINES['hashing'])]
                                   + extra[1:])
    return dict(eps_sha256='3e3a079c78ff2fec7f3330be45d59f5313c5abf017ac8429340659e3fd075d42',
                ticks=TICKS, vertices=VERTICES, lines=LINES, unrounded_curves=calibration(points),
                common_baseline_decimals=tests, raw_hash_and_rounded_codes=raw_hash,
                duplicate_gaps_eps=[abs(VERTICES[5][m-1]-LINES[name])
                                    for m,name in [(1,'single_5'),(5,'5_in_5_baseline')]])


def calculate():
    with (ROOT/'smith-smolin-20261217/comparison.csv').open(newline='') as f:
        old = {r['method']:r for r in csv.DictReader(f)}
    roots = root_intervals()
    p = {(r['inner'],r['outer']):r['total_p'] for r in roots}
    rows = []
    for n,m,value in [(3,19,.19086)]+[(5,k,.19088 if k==16 else None) for k in range(16,53)]:
        actual = p[n,m]
        diff = actual-value if value is not None else None
        rows.append(dict(inner=n,outer=m,paper_total_p=value,local_total_p=actual,
                         delta_p=diff,within=abs(diff)<=5e-6 if diff is not None else None,
                         change_from_previous=actual-p[n,m-1] if (n,m-1) in p else None))
    inc = [r['change_from_previous'] for r in rows if r['inner']==5 and 17<=r['outer']<=51]
    return dict(paper='arXiv:quant-ph/0604107v2',paper_reproduced=False,
                scope='Fig. 2, fixed inner lengths 3 and 5, all positive integer outer lengths',
                scale_digits=90, finite_moments=256, finite_band=64,
                certificates=[certificate(*case) for case in CASES],
                root_intervals=roots, increasing_16_to_51=min(inc)>2e-12,
                smallest_increase=min(inc), gain_over_25=p[5,51]-p[5,25],
                gain_over_16=p[5,51]-p[5,16],
                eps_diagnostic=drawing(old), comparisons=rows)


def plot(result, output):
    """Distinguish the reported range from the longer codes and resolve the peak."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FormatStrFormatter

    with (ROOT/'smith-smolin-20261217/comparison.csv').open(newline='') as f:
        data = [row for row in csv.DictReader(f) if row['kind']=='figure_vertex']
    p = {r['outer']:r['local_total_p'] for r in result['comparisons'] if r['inner']==5}
    fig,(ax,zoom) = plt.subplots(1,2,figsize=(10.2,4.2),width_ratios=(1.85,1),layout='constrained')
    ink,teal,red = '#243c58','#027769','#ba4b22'
    for n,color in [(3,ink),(5,teal)]:
        family = [r for r in data if r['inner']==str(n)]
        x = [int(r['outer']) for r in family]
        ax.plot(x,[float(r['calculated']) for r in family],color=color,label=f'n = {n}, Fig. 2 range')
        ax.scatter(x,[float(r['paper']) for r in family],s=14,edgecolors=color,facecolors='white',
                   label='Fig. 2 vertices' if n==3 else None,zorder=4)
    ax.plot(list(p),list(p.values()),'--',color=teal,label='n = 5, extended')
    ax.set_title('Zero-rate thresholds',loc='left',weight='bold',color=ink)
    ax.set_ylabel('Total depolarizing probability')
    ax.set_ylim(.18998,.19138)
    ax.yaxis.set_major_formatter(FormatStrFormatter('%.4f'))
    for x,label,dx,dy in [(25,'25 (conjecture)',-58,19),(51,'51 (peak)',-53,12)]:
        ax.scatter(x,p[x],s=32,color=red,zorder=5)
        ax.annotate(label,(x,p[x]),xytext=(dx,dy),textcoords='offset points',color=red,fontsize=9)
    ax.legend(loc='lower right',frameon=False,fontsize=9)
    m = list(range(48,53))
    gaps = [(p[51]-p[i])*1e6 for i in m]
    zoom.set_title('Five-bit inner code',loc='left',weight='bold',color=ink)
    zoom.plot(m,gaps,'o-',color=teal,markerfacecolor='white')
    zoom.scatter([51],[0],s=40,color=red,zorder=4)
    zoom.set_xticks(m)
    zoom.set_ylim(-.20,max(gaps)*1.14)
    zoom.set_xlim(47.6,52.55)
    zoom.set_ylabel('Shortfall from peak (×10⁻⁶)')
    for x,gap in zip(m,gaps):
        zoom.annotate(f'{gap:.4f}',(x,gap),xytext=(17 if x in (49,50) else 0,10),textcoords='offset points',
                      ha='center',fontsize=8,color=red if x==51 else ink)
    for axis in (ax,zoom):
        axis.grid(axis='y',color='#d7dfe4',alpha=.65)
        axis.set_xlabel('Outer length m')
        axis.spines[['right','top']].set_visible(False)
    fig.savefig(output,dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    output = args.output
    result = calculate()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with output.with_name('comparison.csv').open('w',newline='') as f:
        rows = result['comparisons']
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    if args.plot:
        plot(result,output.with_name('comparison.png'))


if __name__ == '__main__':
    main()
