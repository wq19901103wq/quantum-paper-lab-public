"""Boozer et al. Theory curves, panels 13d and 14d. Time in nanoseconds."""
import argparse
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import expm_multiply

import boozer_modes as bm

HERE = bm.ROOT/'results'/'boozer-delay-20261217'
REF = HERE/'reference.csv'
X0, LEFT, RIGHT = 4321.484375, 3342.5, 5299.492188
AXES = {13: (3310.507812, 4002.5), 14: (4023.515625, 4717.5)}
PUMPS = {13: .17, 14: .83}
TEXT = {13: .3, 14: .6}
TIMES = range(-1000,1001,10)
TOL = .05


def extract(folder, dest):
    """Read the blue paths only. Calibrated on pdftocairo 26.06.0."""
    with dest.open('w', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['figure','tau_ns','low','high'])
        for fig,(y0,y1) in AXES.items():
            segments = []
            for path in ET.parse(folder/f'p{fig+3}.svg').iter():
                if path.get('stroke')!='rgb(0%, 24.21875%, 99.609375%)':
                    continue
                tokens = path.get('d','').split()
                if not tokens or float(tokens[1])<LEFT:
                    continue
                if tokens[0]!='M' or set(tokens[3::3])!={'L'}:
                    raise ValueError('unexpected vector commands')
                points = list(zip(map(float,tokens[1::3]),map(float,tokens[2::3]),strict=True))
                segments.extend(zip(points,points[1:]))
            for tau in TIMES:
                x = X0 + tau*(RIGHT-X0 if tau>0 else X0-LEFT)/1000
                ys = []
                for (a,b),(c,d) in segments:
                    if min(a,c)<=x<=max(a,c):
                        ys.extend([b,d] if a==c else [b+(d-b)*(x-a)/(c-a)])
                out.writerow([fig,tau,(min(ys)-y0)/(y1-y0),(max(ys)-y0)/(y1-y0)])


def conditional(x):
    """Eq. 17 in the block diagonal subspace of the joint atom and field."""
    blocks, *_ = bm.Model(x).density()
    drift, ops = bm.operators(x)
    rho = np.zeros_like(drift)
    for b,g in zip(blocks,bm.GROUPS,strict=True):
        rho[np.ix_(g,g)] = b
    populations = np.diag(rho).real
    n = populations @ bm.PHOTONS
    atom = populations.reshape(32,9).sum(axis=1)
    rhs = 5*atom[23:].sum()/12-atom[16:23].sum()/4
    flux_error = abs(bm.KAPPA*n-rhs)
    moment = (populations @ (bm.PHOTONS*(bm.PHOTONS-1)))/n**2
    state = sum(j @ rho @ bm.dagger(j) for j in ops[:2])/(2*bm.KAPPA*n)
    eye = sparse.eye(288)
    def kron(a,b):
        return sparse.kron(sparse.csr_matrix(a), sparse.csr_matrix(b), format='csr')
    generator = kron(drift,eye)+kron(eye,drift.conj())
    for j in ops:
        generator += kron(j,j.conj())
    keep = np.flatnonzero(bm.SECTOR[:,None]==bm.SECTOR)
    return generator[keep,:][:,keep],state.ravel()[keep],np.searchsorted(keep,np.arange(288)*289),n,moment,flux_error


def smooth(correlation, dt):
    radius = round(40/dt)
    kernel = np.exp(-.5*(np.arange(-radius,radius+1)*dt/5)**2)
    values = np.concatenate([correlation[:0:-1], correlation])
    return np.convolve(values,kernel/kernel.sum(),mode='valid')[::round(10/dt)]


def curve(x):
    generator, state, diag, n, moment, flux = conditional(x)
    raw = [moment]
    trace = 0.
    for _ in range(26):
        paths = expm_multiply(generator,state,start=0,stop=.040*2*np.pi*2.6,num=81)
        populations = paths[:,diag]
        trace = max(trace,float(np.max(abs(populations.sum(axis=1)-1))))
        corr = (populations @ bm.PHOTONS).real/n
        if abs(corr[0]-raw[-1])>1e-9 or trace>1e-8 or flux>1e-9:
            raise ArithmeticError('moment, trace or flux mismatch')
        raw.extend(corr[1:])
        state = paths[-1].copy()
    values = smooth(np.array(raw),.5)
    change = np.max(abs(values-smooth(np.array(raw[::2]),1.)))
    if change>1e-6:
        raise ArithmeticError('quadrature')
    return values,dict(raw_zero=moment, max_trace_error=trace, flux_error=flux, grid_change=change)


def evaluate(dest, rebuild=False):
    dest.parent.mkdir(parents=True, exist_ok=True)
    values_path = dest.with_name('predictions.json') if rebuild else HERE/'predictions.json'
    if rebuild:
        record = {}
        for fig,x in PUMPS.items():
            values, checks = curve(x)
            record[str(fig)] = dict(values=values.tolist(), checks=checks)
            print('computed',fig,checks,flush=True)
        values_path.write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    curves = json.loads(values_path.read_text())
    prev = json.loads((bm.REF.parent/'metrics.json').read_text())['g2_zero']
    with REF.open() as stream:
        ref = {(int(r['figure']),int(r['tau_ns'])):(float(r['low']),float(r['high']))
               for r in csv.DictReader(stream)}
    rows, panels = [], []
    for fig,x in PUMPS.items():
        record = curves[str(fig)]
        group = []
        for t,local in zip(TIMES,record['values'],strict=True):
            low, high = ref[fig,t]
            center = (low+high)/2
            group.append(dict(figure=fig, x=x, tau_ns=t, blue_low=low, blue_high=high,
                              blue_mid=center, local=local, delta=local-center,
                              passed=max(abs(local-low),abs(local-high))<=TOL))
        zero = group[len(group)//2]
        residual = abs(zero['local']-next(v['smoothed'] for v in prev if v['x']==x))
        if residual>1e-7:
            raise ValueError('zero-delay computation changed')
        errors = [abs(r['delta']) for r in group]
        panels.append(dict(figure=fig, passed_points=sum(r['passed'] for r in group),
                           total=len(group), mean_absolute_delta=sum(errors)/len(group),
                           max_absolute_delta=max(errors), zero=zero, body=TEXT[fig],
                           delta_vs_body=zero['local']-TEXT[fig], zero_check=residual,
                           checks=record['checks']))
        rows.extend(group)
    dest.write_text(json.dumps(dict(panels=panels,tolerance=TOL,paper_reproduced=False),
                               indent=2, allow_nan=False)+'\n')
    with dest.with_name('comparison.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def plot(path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with path.with_name('comparison.csv').open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1,2,sharey=True,figsize=(10,3.8))
    for ax,(panel,x) in zip(axes,PUMPS.items(),strict=True):
        part = [r for r in rows if int(r['figure'])==panel]
        time = np.array(list(TIMES))/1000
        ax.axhline(1,ls='--',color='#9ba9b6',lw=.8)
        for key, label, color in [('blue_mid','Paper theory','#255aa6'),
                                   ('local','Local model','#bc4d1c')]:
            y = [float(r[key]) for r in part]
            ax.plot(time,y,lw=1.6,color=color,label=label)
            ax.scatter([0],[y[100]],color=color,s=19)
        ax.set(xlim=(-1,1),ylim=(0,2.85),xlabel='Delay (µs)')
        ax.set_title(f'Fig. {panel}d     x = {x}',loc='left',fontweight='bold')
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel(r'$g^{(2)}(\tau)$')
    axes[0].legend(frameon=False,loc='upper left')
    fig.tight_layout()
    fig.savefig(path.with_name('comparison.png'),dpi=155)
    plt.close(fig)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--simulate', action='store_true')
    parser.add_argument('--extract', type=Path, help='folder containing p16.svg and p17.svg')
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    if args.extract:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        extract(args.extract,args.output.with_name('reference.csv'))
        if args.output.with_name('reference.csv').read_bytes()!=REF.read_bytes():
            raise ValueError('re-extracted input differs')
    evaluate(args.output,args.simulate)
    if args.plot:
        plot(args.output)
