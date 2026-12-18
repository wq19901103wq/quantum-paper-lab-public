"""Finite, equally spaced Schrödinger bath for Duan & Kimble (kappa=1)."""
import argparse
import csv
import json
from math import erf, erfc, exp, fsum, pi, sqrt
from pathlib import Path

import numpy as np

from cpf_gate import basis

RESULTS = Path(__file__).resolve().parents[1] / 'results'
TIMES = (100, 120, 150, 180, 240)
LAB = (120, 25/8, 5.2/8)
GRIDS = dict(main=(.025, 524288, 64), step=(.05, 262144, 128),
             band=(.025, 524288, 32), spacing=(.025, 262144, 64))


def transform(values, size, inverse=False):
    return (np.fft.ifft if inverse else np.fft.fft)(values, size).tolist()


def truth_table():
    rows = []
    for inputs in ('hh', 'hv', 'vh', 'vv'):
        state = basis(*inputs)
        sign = -1 if inputs == 'hh' else 1
        rows.append(dict(input=inputs, phase=1 if sum(state)>0 else -1,
                         max_dev=max(abs(v-sign/sqrt(2)) for v in state)))
    return rows


def kernel(period, bands, n):
    """Gram column of the integrated bath modes, in units of step h.

    j=-bands*period ... bands*period. Fold only after integrating
    exp(i omega t) over a step. Both endpoint weights vanish.
    """
    if n > period or period & (period-1) or bands < 1:
        raise ValueError('invalid reservoir grid')
    x = np.arange(1, period, dtype=float)/period
    weights = np.zeros_like(x)
    for k in range(bands):
        weights += 1/(k+x)**2
    w = np.r_[1., (weights+weights[::-1])*(np.sin(pi*x)/pi)**2]
    return [z.real/period for z in transform(w, period)[:n]]


def dot(x, y):
    return fsum(a*b for a, b in zip(x, y))


class Pulse:
    def __init__(self, T, h, column, tail=80):
        self.h = h
        n = round((T+tail)/h)
        self.n = n
        if len(column) < n:
            raise ValueError('short memory column')
        # Embed the symmetric Toeplitz Gram matrix in a circulant.
        size = 1 << (2*n-1).bit_length()
        self.gram = transform(column[:n] + [0.]*(size-2*n+1) + column[n-1:0:-1], size)
        f = [exp(-25*((i+.5)*h/T-.5)**2) if (i+.5)*h < T else 0. for i in range(n)]
        drive = self.project(f)
        scale = sqrt(h*dot(f, drive))
        self.f = [v/scale for v in f]
        self.drive = [v/scale for v in drive]

        # Causal generating series at |z|<1. Wrap terms start at >=4n,
        # suppressed by at least exp(-36). Only the first n terms are used.
        size *= 2
        r = exp(-9/n)
        self.radii = [r**i for i in range(n)]
        def series(v):
            return transform([a*b for a,b in zip(v, self.radii)], size)
        self.memory = series([column[0]/2] + column[1:n])
        self.source = series(self.drive)
        # Midpoint to endpoint derivative: 2(1-z)/(h(1+z)).
        roots = transform([0., r], size)
        self.derivative = [2*(1-z)/(h*(1+z)) for z in roots]

    def project(self, v):
        size = len(self.gram)
        prod = [a*b for a,b in zip(self.gram, transform(v, size))]
        return [z.real for z in transform(prod, size, True)[:self.n]]

    def branch(self, g, decay):
        # e=-iB. Eliminate B and all bath amplitudes in the midpoint equations.
        c, b = [], []
        for d, k, f in zip(self.derivative, self.memory, self.source):
            x = -f/(d+k+g*g/(d+decay))
            c.append(x)
            b.append(g*x/(d+decay))

        def recover(v):
            return [z.real/r for z,r in zip(transform(v, len(v), True), self.radii)]
        c, b = recover(c), recover(b)
        # In the free interaction frame the outgoing modes are the integrated
        # Fourier coefficients of f+c. Their exact finite sum uses the Gram.
        out = [x+y for x,y in zip(self.f,c)]
        field = self.project(out)
        power = self.h*dot(out, field)
        def final_sq(mid):
            return (2*fsum((-x if i%2 else x) for i,x in enumerate(mid)))**2
        cavity, atom = final_sq(c), final_sq(b)
        loss = 1-power-cavity-atom
        integral = 2*decay*self.h*dot(b,b)
        row = dict(power=power, cavity=cavity, atom=atom, Ps=loss,
                   integrated=integral, residual=loss-integral,
                   overlap=self.h*dot(self.f,field)/sqrt(power))
        return row, out, field


def peak(y, h):
    i = max(range(len(y)), key=lambda j: abs(y[j]))
    left, center, right = map(abs, y[i-1:i+2])
    shift = (right-left)/(2*(2*center-left-right))
    return dict(peak_time=(i+.5+shift)*h, amplitude=center+shift*(right-left)/4)


def simulate(grid):
    h, period, bands = grid
    column = kernel(period, bands, round(320/h))
    rows, shapes, peaks, empties = [], [], {}, {}
    for T in TIMES:
        pulse = Pulse(T, h, column)
        empty, _, reflected = pulse.branch(0, 0)
        empties[T] = empty
        if T == 240:
            peaks['input'] = peak(pulse.drive,h)
            peaks['empty'] = peak([x/sqrt(empty['power']) for x in reflected],h)
            peaks['empty']['delay'] = peaks['empty']['peak_time']-peaks['input']['peak_time']
        cases = [(3,1.)]
        if T == 120:
            cases = [(g,1.) for g in range(2,7)] + [LAB[1:]]
        if T == 240:
            cases = [(g,1.) for g in range(6,0,-1)]
        for a in (1., .5):
            for g,gamma in cases:
                row, out, field = pulse.branch(g,a*gamma)
                m, u = empty['overlap'], row['overlap']
                p, q = empty['power'], row['power']
                row.update(a=a,T=T,g=g,gamma=gamma,F=((2-m+u)/4)**2,
                           F_cond=(2-m*sqrt(p)+u*sqrt(q))**2/(4*(2+p+q)))
                rows.append(row)
                if T == 240:
                    unit = [v/sqrt(q) for v in out]
                    if g == 6:
                        ref = [v/sqrt(q) for v in field]
                    ov = h*dot(unit,ref)
                    shapes.append(dict(a=a,g=g,phase=0. if u>=0 else pi,
                                       infidelity=max(0.,1-ov**2),L2=sqrt(max(0.,2-2*ov))))
    return dict(h=h, period_steps=period, dw=2*pi/(period*h), cutoff=2*pi*bands/h,
                modes=2*period*bands+1, rows=rows, empty=empties, peaks=peaks, shapes=shapes)


def table(rows):
    return {tuple(float(r[k]) for k in ('a','T','g','gamma')): r for r in rows}


def comparison(main, truth):
    with (RESULTS/'kimble-crosscheck-20261214/original.csv').open() as f:
        refs = {(r['figure'],r['series'],r['x']): float(r['paper'])
                for r in csv.DictReader(f) if r['figure'] in ('2a','2b','2c')}
    refs['2a','empty','delay'] = refs['2a','empty','peak_time']-refs['2a','input','peak_time']
    data = table(main['rows'])
    def item(a, fig, series, x, target, value, tol, upper=False):
        delta = value-target
        ok = None if tol is None else (delta < 0 if upper else abs(delta) <= tol)
        return dict(a=a,figure=fig,series=series,x=x,paper=target,value=value,delta=delta,
                    tolerance=tol,rule='<' if upper else ('abs_delta' if tol else 'report'),
                    passed=ok)
    for r in truth:
        yield item('', 'Eq1','phase_reset_error',r['input'],0.,r['max_dev'],1e-12)
    for a in (1.,.5):
        for name, values in main['peaks'].items():
            for x, v in values.items():
                yield item(a,'2a',name,x,refs['2a',name,x],v,None if x=='amplitude' else 2.)
        for T in TIMES:
            yield item(a,'2b','F',T,refs['2b','F',str(T)],data[a,T,3,1]['F'],.0006)
        for g in range(2,7):
            yield item(a,'2c','Ps',g,refs['2c','Ps',str(g)],data[a,120,g,1]['Ps'],.004)
        yield item(a,'text','Pe','lab',.008,data[(a,*LAB)]['Ps']/4,.001)
        scan = [r for r in main['shapes'] if r['a']==a]
        for k in ('phase','infidelity','L2'):
            bound = 1e-6 if k=='phase' else 1e-4
            yield item(a,'text',k,'max',bound,max(r[k] for r in scan),0.,True)


def continuum_bounds():
    """Grid-independent lower bounds for all a in [1/2, 1], see report."""
    # L2 distance from the normalized truncated pulse to the entire Gaussian.
    retained = erf(5/sqrt(2))
    eps = sqrt(2*erfc(5/sqrt(2))/(1+sqrt(retained)))
    fidelity = {}
    for T in TIMES:
        sigma = 5/T
        empty_error = (4*sigma + 2*eps)**2/2
        # ||(R-R(0)) f|| using the second and fourth Gaussian moments.
        distance = sqrt(82/72**2 * sigma**2 + 12*sigma**4) + 2*eps
        overlap = sqrt(1-(distance*19/17)**2)
        fidelity[T] = ((3-empty_error+overlap)/4)**2

    # On |omega|<=1, loss is at least its DC value for g>=2.
    T, lab_g, lab_gamma = LAB
    mass = 1-4/(pi*T*sqrt(pi/50)*retained)
    def loss_floor(g, gamma):
        rate = gamma/2  # minimum over the two conventions and all values between
        return mass*2*rate*g**2/(g**2+rate/2)**2
    return dict(a_interval=[.5, 1.], pulse_distance=eps, mass_in_band_min=mass,
                F=fidelity, Ps={g:loss_floor(g, 1) for g in range(2, 7)},
                Pe=loss_floor(lab_g, lab_gamma)/4)


def run(output):
    truth = truth_table()
    grids = {name: simulate(grid) for name,grid in GRIDS.items()}
    main = grids['main']
    rows = table(main['rows'])
    def differences(other):
        return {k:max(abs(rows[p][k]-float(other[p][k])) for p in other)
                for k in ('F','Ps')}
    checks = {name:differences(table(grid['rows'])) for name,grid in grids.items()
              if name!='main'}
    with (RESULTS/'photonic-cpf-20261214/branches.csv').open() as f:
        prior = table(r for r in csv.DictReader(f) if float(r['a']) in (1.,.5))
    expected = {(a,*case) for a in (1.,.5) for case in
                [(T,3,1) for T in TIMES]+[(120,g,1) for g in range(2,7)]+[LAB]}
    if prior.keys()!=expected:
        raise ValueError('incomplete time-domain reference')
    checks['time_domain'] = differences(prior)
    balance = max(abs(r['residual']) for grid in grids.values()
                  for r in grid['rows']+list(grid['empty'].values()))
    converged = balance<=1e-8 and all(max(v.values()) <= (1e-5 if k=='time_domain' else 1e-6)
                                     for k,v in checks.items())
    items = list(comparison(main,truth))
    metrics = dict(source='quant-ph/0309187v1',main_a=1,tail=80,truth=truth,
                   grids=grids,max_differences=checks,max_balance_error=balance,
                   converged=converged,comparison=items,continuum_bounds=continuum_bounds())
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(metrics,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with output.with_name('comparison.csv').open('w',newline='',encoding='utf-8') as f:
        writer = csv.DictWriter(f,fieldnames=items[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(items)
    print(checks, 'max_balance_error',balance,'converged',converged)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
