"""Fern and Whaley Fig. 5. Exact syndrome averages for every length 2 through 150."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]/'results'/'fern-envelope-20261217'
EPS_Y = .12/4000
LIMIT = 150


class Repetition:
    """Flatten all binomial weights for a vector of candidate lengths."""
    def __init__(self, lengths):
        self.lengths = np.asarray(list(lengths),dtype=int)
        self.index = np.repeat(np.arange(len(self.lengths)),self.lengths+1)
        self.starts = np.cumsum(self.lengths+1)-self.lengths-1
        self.k = np.arange(len(self.index))-self.starts[self.index]
        self.j = self.lengths[self.index]-self.k
        self.c = np.array([math.comb(j+k,k) for j,k in zip(self.j,self.k)],dtype=float)

    def components(self, p1, p2):
        """Return H(X|S), ln 2 - H(Z|X,S) per block, in nats."""
        a = np.broadcast_to(p1,self.lengths.shape)[self.index]
        q = a+p2
        r = 1-q
        if np.any((q<=0)|(q>.5+1e-15)|(a<0)|(r<2*a)) or p2<0:
            raise ValueError('outside low-noise branch')
        weight = self.c*r**self.j*q**self.k
        x = np.logaddexp(0.,(self.j-self.k)*np.log(q/r))
        z = np.abs(1-2*a/r)**self.j*np.abs(1-2*a/q)**self.k
        # Avoid loss of the phase information when z is much smaller than 1.
        small = z<.01
        zz = z[small]**2
        phase = np.empty_like(z)
        phase[small] = zz*(.5+zz*(1/12+zz*(1/30+zz*(1/56+zz/90))))
        v = z[~small]
        phase[~small] = .5*((1+v)*np.log1p(v)+(1-v)*np.log(np.maximum(1-v,1e-300)))
        return tuple(np.add.reduceat(weight*w,self.starts) for w in (x,phase))

    def info(self, p1, p2):
        bit,phase = self.components(p1,p2)
        return phase-bit

    def roots(self, p2):
        if not 0<=p2<=.5:
            raise ValueError('invalid p2')
        lo = np.zeros(len(self.lengths))
        if p2==.5:
            return lo
        hi = lo+min(.12,.5-p2)
        if not np.all(self.info(hi,p2)<0):
            raise ArithmeticError('upper endpoint')
        for _ in range(46):
            mid = (lo+hi)/2
            good = self.info(mid,p2)>0
            lo,hi = np.where(good,mid,lo),np.where(good,hi,mid)
        return (lo+hi)/2


def winner(roots):
    """Separate n=1, even where direct hashing beats every code."""
    if not np.any(roots):
        return None,0.,None
    second,first = np.argsort(roots[1:])[-2:]+1
    return int(first+1),float(roots[first]),float(roots[first]-roots[second])


def scores(rows,grid):
    result = {}
    for line in ('hashing','code'):
        values = [abs(r['delta_eps']) for r in rows if r['grid']==grid and r['line']==line]
        result[line] = dict(count=len(values),half_width=sum(x<=2.5 for x in values),
                            rounded=sum(x<=.5 for x in values),maximum_eps=max(values),
                            maximum_at_index=values.index(max(values)))
    return result


def crossing(n):
    """p2 at which length n+1 overtakes n near the red marker."""
    pair = Repetition((n,n+1))
    def gap(b):
        left,right = pair.roots(b)
        return right-left
    lo,hi = .381,.384
    if not gap(lo)<0<gap(hi):
        raise ArithmeticError('adjacent roots not bracketed')
    for _ in range(32):
        mid = (lo+hi)/2
        if gap(mid)>0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def inspect_marker(point):
    """Compare the cap with the first excluded length. No extrapolation of the curve."""
    x0,y0 = point
    ext = Repetition(range(1,232))
    records = []
    for name,b in [('center',(x0-1140)/11440),('right',(x0+1-1140)/11440),
                   ('149-150',crossing(149)),('150-151',crossing(150))]:
        roots = ext.roots(b)
        a = float(roots.max())
        best = (1+np.flatnonzero(roots>=a-1e-13)).tolist()
        dx,dy = 1140+11440*b-x0,800+a/EPS_Y-y0
        # Compare same-parity steps at the winning p1. Require a margin for rounding.
        q = a+b
        r = 1-q
        moment = r*(1-2*a/r)**2+q*(1-2*a/q)**2
        ratio = 4*q*r*231/232/moment**2
        bit,phase = ext.components(a,b)
        if ratio<=1+1e-6 or not np.all(bit[-2:]>phase[-2:]+1e-9):
            raise ArithmeticError('unresolved long code at marker')
        records.append(dict(case=name,p2=b,p1=a,best_through_231=best,dx_eps=dx,dy_eps=dy,
                            within=abs(dx)<=.5 and abs(dy)<=.5,
                            p1_149_to_152=roots[148:152].tolist(),tail_ratio=ratio,
                            bit_minus_phase_230_231=(bit-phase)[-2:].tolist()))
    return records


def calculate():
    ref = json.loads((ROOT/'vertices.json').read_text())
    if (len(ref['code'])!=100 or len(ref['hashing'])!=100 or
            [x for x,y in ref['code']]!=[x for x,y in ref['hashing']]):
        raise ValueError('unexpected EPS vertices')
    solver = Repetition(range(1,LIMIT+1))
    rows,offgrid = [],[]
    for i,(x,_) in enumerate(ref['code']):
        if abs((x-1140)*99-i*5720)*2>99:
            offgrid.append(i)
        for grid,p2 in [('eps',(x-1140)/11440),('uniform',i/198)]:
            if grid=='eps' or (x-1140)*99!=5720*i:
                roots = solver.roots(p2)
            n,value,gap = winner(roots)
            for line,local in [('hashing',float(roots[0])),('code',value)]:
                y = ref[line][i][1]
                paper = (y-800)*EPS_Y
                err = (local-paper)/EPS_Y
                rows.append(dict(grid=grid,index=i,line=line,x=x,y=y,p2=p2,paper_p1=paper,
                                 local_p1=local,delta_p1=local-paper,delta_eps=err,within=abs(err)<=2.5,
                                 n=n if line=='code' else 1,lead=gap if line=='code' else None))
    return dict(paper='arXiv:0708.1597v3',paper_reproduced=False,source_sha256=ref['sha256'],
                figure=5,bit_flip_lengths=[2,LIMIT],off_grid=offgrid,tolerance_p1=2.5*EPS_Y,
                scores={name:scores(rows,name) for name in ('eps','uniform')},
                marker=inspect_marker(ref['marker']),comparisons=rows)


def extract(path):
    """Read only the two curves and the cross, excluding the legend."""
    import hashlib
    import re
    data = path.read_bytes()
    text = data.decode('latin1')
    if '/gnulinewidth 5.000 def' not in text:
        raise ValueError('unexpected EPS linewidth')
    marker = re.search(r'Optimal up to here.*?\n(\d+) (\d+) Crs',text,re.S)
    result = dict(sha256=hashlib.sha256(data).hexdigest(),marker=list(map(int,marker.groups())))
    for key,title in [('hashing','Hashing bound'),('code','Correctable noise')]:
        start = text.split('('+title+')]',1)[1].split('637 0 V\n',1)[1]
        poly = re.match(r'\d+ \d+ M\n(?:-?\d+ -?\d+ V\n)+',start)[0]
        rows = []
        x,y = 0,0
        for line in poly.splitlines():
            dx,dy = map(int,line.split()[:2])
            x,y = x+dx,y+dy
            rows.append([x,y])
        result[key] = rows
    return result


def plot(data,path):
    """Plot the original-axis comparison separately from the length-cap diagnostic."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs = plt.subplots(2,2,figsize=(11.4,6.7),layout='constrained',height_ratios=[1.3,1])
    (ax,steps),(err,zoom) = axs
    navy,teal,red = '#1f4071','#008376','#bf482d'
    for line,color,label in [('hashing',red,'Hashing'),('code',teal,'Repetition code')]:
        rows = [r for r in data['comparisons'] if r['grid']=='eps' and r['line']==line]
        b = [r['p2'] for r in rows]
        ax.plot(b,[r['local_p1'] for r in rows],color=color,lw=1.7,label=label)
        ax.scatter(b[::3],[r['paper_p1'] for r in rows[::3]],s=17,facecolors='none',
                   edgecolors=color,zorder=3,label='Paper (every third point)' if line=='code' else None)
        err.plot(b,[r['delta_eps'] for r in rows],'.-',color=color,ms=4,lw=.8)
    ax.set(title='A    Thresholds by noise channel',ylabel='Threshold $p_1$',ylim=(-.004,.12))
    ax.legend(frameon=False)
    err.axhspan(-2.5,2.5,color='#ebf4f8',zorder=-2)
    err.axhline(0,color='gray',lw=.65)
    err.set(title='B    Residuals within the half-linewidth band',ylabel='Computed − paper (EPS units)',
            ylim=(-2.7,2.7),yticks=[-2.5,-1,0,1,2.5])
    steps.step(b[:-1],[r['n'] for r in rows[:-1]],where='mid',color=navy)
    steps.axhline(150,color='gray',ls=':',lw=.9)
    steps.set(title='C    Best length at sampled points',ylabel='Bit-flip code length',
              yticks=[5,50,100,150],ylim=(0,163))
    for panel in (ax,steps,err):
        panel.set(xlim=(0,.5),xlabel='$p_2$')
    x = np.linspace(-3,7,51)
    pair = Repetition(range(149,152))
    v = np.array([pair.roots((5511+t-1140)/11440) for t in x])
    for j,color in enumerate((navy,teal,red)):
        zoom.plot(x,1e9*(v[:,j]-v[:,1]),label=f'n = {149+j}',color=color)
    zoom.axvspan(-.5,.5,color='#eee8d9',zorder=-2)
    for marker in data['marker'][2:]:
        zoom.plot(marker['dx_eps'],0,'o',color='white',mec='black',ms=5)
    zoom.legend(loc='lower left',frameon=False,ncol=3,fontsize=9)
    zoom.set(title='D    Where longer codes take the lead',ylabel='Gain over n = 150 (×10⁻⁹)',
             xlim=(-3,7),ylim=(-17,7),xlabel='Horizontal distance from the red cross (EPS units)')
    for panel in axs.flat:
        panel.spines[['top','right']].set_visible(False)
        panel.grid(axis='y',alpha=.18)
        panel.title.set_color(navy)
    fig.savefig(path,dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--plot',action='store_true')
    ap.add_argument('--check-eps',type=Path)
    args = ap.parse_args()
    if args.check_eps and extract(args.check_eps)!=json.loads((ROOT/'vertices.json').read_text()):
        raise ValueError('source differs from archived coordinates')
    out = args.output
    data = calculate()
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    with out.with_name('comparison.csv').open('w',newline='') as f:
        rows = data['comparisons']
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    if args.plot:
        plot(data,out.with_name('comparison.png'))


if __name__=='__main__':
    main()
