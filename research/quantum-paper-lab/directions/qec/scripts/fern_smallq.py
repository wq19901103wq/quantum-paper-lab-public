"""Fern & Whaley, p. 6. Single bit-flip length at fixed independent qZ."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import fern_single as single

h = single.hashing.h


def bisect(fn, low, high):
    """First sign change for a monotone crossing from negative to positive."""
    if not fn(low) < 0 < fn(high):
        raise ValueError('root not bracketed')
    for _ in range(50):
        mid = (low+high)/2
        if fn(mid)>0:
            high = mid
        else:
            low = mid
    return (low+high)/2


def finite(z, n=None):
    """Invert all allowable qZ's together, or just the given length."""
    def margin(x):
        values = single.thresholds(x)
        return z - (values.max() if n is None else values[n-1])
    x = bisect(margin, 0., .5)
    if n is None:
        winners = np.flatnonzero(single.thresholds(x-1e-12)>z)
        if len(winners)!=1 or single.thresholds(x+1e-12).max()>=z:
            raise ArithmeticError('unresolved winner')
        n = int(winners[0])+1
    return x,n


def entropy(x, z, n):
    """Independent sum over actual error weights with complement log odds."""
    def term(k):
        prob = math.exp(math.log(math.comb(n,k))+k*math.log(x)+(n-k)*math.log1p(-x))
        a = (2*k-n)*math.log((1-x)/x)
        return prob*(max(0.,a)+math.log1p(math.exp(-abs(a))))/math.log(2)
    return math.fsum(term(k) for k in range(n+1))+h((1-(1-2*z)**n)/2)


def prop3(x,z):
    """Unreduced infinite-length equality for independent X and Z flips."""
    pi,px,py,pz = (1-x)*(1-z),x*(1-z),x*z,(1-x)*z
    return 2*(x*(1-x))**1.5 - (px-py)**2*(1-x) - (pi-pz)**2*x


def row(z):
    approx = round(.5/z)
    x,n = finite(z)
    ref = finite(z,approx)[0]
    baseline = finite(z,1)[0]
    inf = bisect(lambda q: prop3(q,z), .01, .5)
    printed = (1-math.sqrt(1-(1-2*z)**4))/2
    epsilon = .5-inf*(1-z)
    ycoef,zcoef = inf*z/epsilon**2, (1-inf)*z/epsilon**2
    residual = max(abs(entropy(a,z,b)-1) for a,b in [(x,n),(ref,approx),(baseline,1)])
    if residual>=1e-10:
        raise ArithmeticError('root not confirmed')
    return dict(qz=z, paper_length=approx, best_length=n, difference=n-approx,
                ratio=n/approx, scaled_length=n*z, hashing_qx=baseline,
                suggested_length_qx=ref, best_qx=x, gain_pp=100*(x-ref),
                max_entropy_residual=residual, paper_infinite_qx=printed,
                infinite_qx=inf, infinite_delta=inf-printed, infinite_pass=abs(inf-printed)<=1e-12,
                py_coefficient=ycoef, py_delta=ycoef-.25, pz_coefficient=zcoef, pz_delta=zcoef-.5)


def normal(step):
    """Diagnostic limit with t=n*qZ fixed. Locate a stationary point, not a global bound."""
    nodes = np.linspace(-16, 16, round(32/step)+1)
    weight = np.exp(-nodes**2/2)*step/math.sqrt(2*math.pi)
    weight[[0,-1]] *= .5

    def solve(t):
        u = math.exp(-2*t)
        target = 1-h((1-u)/2)
        def residual(s):
            r = np.logaddexp(0.,-s*s/2-s*nodes)
            return target-float(weight@r)/math.log(2)
        s = bisect(residual, .01, 12.)
        slope = -float(weight@((s+nodes)/(1+np.exp(s*s/2+s*nodes))))/math.log(2)
        # At a'(t)=0, s=4*a*sqrt(t) obeys s'=s/(2*t).
        stationary = slope*s/(2*t)+u*math.log2((1+u)/(1-u))
        return s/(4*math.sqrt(t)), stationary
    t = bisect(lambda t:solve(t)[1], .75, 1.5)
    return dict(step=step,t=t,a=solve(t)[0],at_paper_t=solve(.5)[0])


def calculate():
    rows = [row(z) for z in (.01,.005,.002,.001)]
    point = dict(qx=.457, qz=.001, lengths=[500,1101],
                 entropies=[entropy(.457,.001,n) for n in (500,1101)])
    return dict(paper_reproduced=False, max_length=1500, comparisons=rows,
                diagnostic_same_channel=point, diagnostic_normal=[normal(.025),normal(.01)])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    output = parser.parse_args().output
    result = calculate()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with output.with_name('comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(result['comparisons'][0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])
