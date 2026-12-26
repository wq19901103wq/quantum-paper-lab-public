"""Adesso, Serafini & Illuminati, quant-ph/0402124v3. Vacuum I. Logs in nats."""
import argparse
import csv
import json
from pathlib import Path
import re

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import xlogy

import adesso_extremal_entanglement as old

BASE = old.ROOT/'results/entropy-inversion-20261226'
TARGET = {1:1.,2:.5,3:.25,4:1/6}
SEED = 20261226


def power(p, nu):
    if p == 2:
        return 1/nu
    if p == 3:
        return 4/(3*nu**2+1)
    if p == 4:
        return 2/(nu*(nu**2+1))
    return 1/(((nu+1)/2)**p-((nu-1)/2)**p)


def entropy(p, *values):
    if p == 1:
        return sum(xlogy((v+1)/2,(v+1)/2)-xlogy((v-1)/2,(v-1)/2) for v in values)
    return (1-np.prod([power(p,v) for v in values],axis=0))/(p-1)


def inverse(p, sp):
    if p == 2:
        return 1/(1-sp)
    if p == 3:
        return np.sqrt((4/(1-2*sp)-1)/3)
    if p == 4:
        return 2/np.sqrt(3)*np.sinh(np.arcsinh(3*np.sqrt(3)/(1-3*sp))/3)
    return brentq(lambda x:entropy(p,x)-sp,1.,1e4,xtol=2e-14)


def spectrum(p, sp, d=0., u=0.):
    """u=0 GLEMS, u=1 GMEMS; fill the interval keeping Sp fixed."""
    high = inverse(p,sp)
    if d == 0:
        single = sp/2 if p==1 else sp/(1+np.sqrt(1-(p-1)*sp))
        top = inverse(p,single)
    else:
        top = brentq(lambda x: entropy(p,x,x+2*abs(d))-sp,1.,high)
    x = 1+u*(top-1)
    if u==1:
        return x,x+2*abs(d)
    single = sp-entropy(p,x) if p==1 else (sp-entropy(p,x))/power(p,x)
    return x,inverse(p,single)


def en(a,b,x,y):
    delta = 2*(a*a+b*b)-x*x-y*y
    det = (x*y)**2
    return np.maximum(0.,.5*np.log((delta+np.sqrt(np.maximum(0.,delta**2-4*det)))/(2*det)))


def matrix(a,b,x,y):
    """Construct both correlations from symplectic invariants and verify by diagonalization."""
    # Avoid subtracting two large equal invariants at a symmetric GMEMS.
    f = ((y-x)**2-(a-b)**2)*((y+x)**2-(a-b)**2)/4
    h = ((a+b)**2-(x+y)**2)*((a+b)**2-(x-y)**2)/4
    if min(f,h)<-1e-10:
        raise ValueError((a,b,x,y))
    q = np.sqrt(max(0., f)/(a*b))/2
    t = np.sqrt(max(0., h)/(a*b))/2
    cm = old.cm_from_standard(a,b,q+t,q-t)
    if np.linalg.eigvalsh(cm).min() <= 0:
        raise ValueError("Not positive definite")
    i,j,pt = old.sympl_and_pt_min(cm)
    return cm,i,j,max(0.,-np.log(pt))


def node(p,a,b,printed=True):
    """Eqs. (83)-(85), including the repeated mu1 of the v3 text."""
    h = a*a+b*b
    if p==3:
        g = np.sqrt((a*a if printed else h/2)-1/3)
    elif p==4:
        g = np.sqrt((h-2+np.sqrt(h*(h-1)+1))/3)
    return entropy(p,g)


def equal_s(p,sp,d):
    """At fixed Sp, solve for PT^2 common to both endpoint spectra."""
    l,h = spectrum(p,sp,d,0)
    x,y = spectrum(p,sp,d,1)
    z = ((x*y)**2-(l*h)**2)/(l*l+h*h-x*x-y*y)
    return np.sqrt((z+(x*y)**2/z+x*x+y*y)/4-d*d)


def at_ratio(p,r):
    sp = TARGET[p]
    a = inverse(p,sp*r)
    return en(a,a,*spectrum(p,sp,0,1)),en(a,a,*spectrum(p,sp))


def error(p,r):
    eg,el = at_ratio(p,r)
    return abs(eg-el)/(eg+el) if eg+el>0 else np.nan


def certify():
    """Independent scalar calculation at fixed Tr rho^4=1/2 and a=b=1419/1000."""
    from decimal import Decimal as D, localcontext

    with localcontext() as ctx:
        ctx.prec = 65
        a = D('1.419')
        def zero(f):
            lo,hi = D(1),D(2)
            assert f(lo)<0<f(hi)
            for _ in range(210):
                t = (lo+hi)/2
                if f(t)<0:
                    lo = t
                else:
                    hi = t
            return (lo+hi)/2
        left = zero(lambda t:t**3+t-4)
        right = zero(lambda t:t*(t+1)**2-8)
        z = lambda t:t**3/(t**3+4)
        optimum = zero(lambda t:(1+4*a*a-z(t))*t-12)
        assert left < optimum < right
        rows = {}
        for key,t in [('GLEMS',left),('interior',D('1.386')),('GMEMS',right),('peak',optimum)]:
            delta = 8/t-1-t*t
            h = 4*a*a-delta
            pt2 = (h-(h*h-4*t*t).sqrt())/2
            rows[key] = dict(T=str(t),delta=str(delta),pt2=str(pt2),en=str(-pt2.ln()/2))
            # For a=b the normal-mode variances are a±q, a±p.
            cc = (delta-2*a*a)/2
            r = max(D(0),(a*a+cc)**2-t*t).sqrt()/(2*a)
            v = ((a*a-cc)**2-t*t).sqrt()/(2*a)
            q,p = r+v,r-v
            x,y = sorted([((a+w*q)*(a+w*p)).sqrt() for w in [1,-1]])
            cm,i,j,val = matrix(float(a),float(a),float(x),float(y))
            rows[key].update(q=str(q),p=str(p),x=str(x),y=str(y),
                             matrix=cm.tolist(),spectrum=[i,j],sp=entropy(4,i,j),direct_en=val)
        edge = max(D(rows[k]['en']) for k in ('GLEMS','GMEMS'))
        return dict(a=str(a),spectra=rows,excess=str(D(rows['interior']['en'])-edge),
                    peak_excess=str(D(rows['peak']['en'])-edge))


def slices():
    rows = []
    for p,sp in TARGET.items():
        for d in (0.,.05,.125):
            lo,hi = spectrum(p,sp,d),spectrum(p,sp,d,1.)
            # Both families entangled just above the larger PPT threshold.
            start = max(np.sqrt((1+x*x+y*y+(x*y)**2)/4-d*d) for x,y in [lo,hi])
            special = {}
            if p>2:
                meet = equal_s(p,sp,d)
                leaf = brentq(lambda s: node(p,s+d,s-d)-sp,1.16,5.)
                special = dict(equal=meet,printed=leaf)
                if p==4:
                    special['peak_onset'] = np.sqrt((hi[0]**3*hi[1]**3/((hi[0]*hi[1])**3+4)
                                                    +12/(hi[0]*hi[1])-1)/4-d*d)
            grid = [(str(k),s) for k,s in enumerate(np.linspace(start+1e-5,3.,33))]
            for key,s in grid+list(special.items()):
                a,b = s+d,s-d
                values,errors = [],[]
                for u in np.linspace(0,1,33):
                    x,y = spectrum(p,sp,d,u)
                    cm,i,j,val = matrix(a,b,x,y)
                    values.append(val)
                    errors.append(max(abs(x-i),abs(y-j),abs(entropy(p,max(i,1.),j)-sp),
                                      abs(val-en(a,b,x,y))))
                gl,gm = values[0],values[-1]
                rows.append(dict(p=p,sp=sp,d=d,key=key,s=s,a=a,b=b,gm=gm,gl=gl,gap=gm-gl,
                                 min_en=min(values),max_en=max(values),max_residual=max(errors),
                                 overshoot=max(values)-max(gm,gl),undershoot=min(gm,gl)-min(values),
                                 spread=np.ptp(values)))
    return rows


def hierarchy():
    rng = np.random.default_rng(SEED)
    rows = []
    for n in (2,3,5):
        z = rng.uniform(0,5,20000)
        if n==2:
            u = rng.random(len(z))
            frac = np.array([u,1-u])
        else:
            frac = rng.dirichlet(np.ones(n),size=len(z)).T
        nu = np.exp(frac*z)
        for p in (1,1.5,2,2.5,3,4):
            conc = entropy(p,np.exp(z))
            flat = entropy(p,*([np.exp(z/n)]*n))
            observed = entropy(p,*nu)
            if n==2 and p==1:
                cloud = 1-np.exp(-z),observed
            low,high = (conc,flat) if p<=2 else (flat,conc)
            rows.append(dict(n=n,p=p,count=len(z),violations=np.count_nonzero(
                (observed<low-1e-10)|(observed>high+1e-10)),min_gap=min((observed-low).min(),
                                                                        (high-observed).min())))
    return rows,cloud


def purity():
    values = json.loads((old.BASE/'metrics.json').read_text())['average_log_negativity']
    rows = []
    for r in values:
        m,n,g = r['mu1'],r['mu2'],r['mu']
        h = (m+n)**2-4*m*m*n*n/g
        bracket = -1/g+(m+n)/(2*m*m*n*n)*(m+n-np.sqrt(h))
        v = 1/m**2+1/n**2-1/(2*g*g)-.5
        rows.append(dict(**r,bracket90=bracket,diff90=-.5*np.log(bracket)-r['en_max'],
                         diff91=-.5*np.log(v-np.sqrt(v*v-1/g**2))-r['en_min']))
    gl,gm = spectrum(2,.8),spectrum(2,.8,0,1)
    pair = [matrix(1/.19,1/.19,*xy)[-1] for xy in (gl,gm)]
    return dict(old=rows,SL_080_SLi_081=pair,relative=(pair[1]-pair[0])/sum(pair))


def paths(chunk):
    # Ghostscript S strokes start with absolute moveto, then relative offsets.
    pts = []
    for data in re.findall(r"^([-\d.\s]+?) S$",chunk,re.M):
        path = np.cumsum(np.array(data.split(),float).reshape(-1,2),axis=0)
        pts.extend(path.round(5).tolist())
    return pts


def extract(source):
    figs = {}
    lines = (source/'DeltaSvsP.eps').read_text('latin1').split('1.24894 w')[1]
    for sl,chunk in zip((.1,.5,.8),re.split(r'\[ [^\n]*\] 0 d',lines)):
        figs[f'sl{sl}'] = paths(chunk)
    for p in TARGET:
        data = (source/f'Error{p}.eps').read_text('latin1')
        _,main,inset = data.split('255 0 r3\n')
        figs[f'main{p}'] = paths(main.split('[ 0.')[0])
        figs[f'inset{p}'] = paths(inset)
    return figs


def width(p,sl):
    x = 1/(1-sl)
    return abs(entropy(p,x)-entropy(p,np.sqrt(x),np.sqrt(x)))


def axes(key):
    """Map tick positions to data. Widths read from EPS strokes."""
    if key.startswith('sl'):
        return (1,166.12,295.36/7,0,55.58,24.74/.2,1.24894,1,8)
    p = int(key[-1])
    if key.startswith('main'):
        left = [167.95,166.47,179.35,183.23][p-1]
        right = 419.59 if p==2 else 418.45
        if p==1:
            return (.8,left,(right-left)/1.2,.2,74.71,(211.41-74.71)/.8,1.39472,.5,2)
        return (.8,left,(right-left)/1.2,0,47.22,164.19,1.39472,.5,2)
    left,right,y0,bottom,top,step,w = {
        1:(261.09,405.94,.10,119.75,203.01,.10,.760465),
        2:(260.35,407.09,.02,131.36,203.11,.04,.770374),
        3:(275.11,405.94,0,122.21,196.32,.008,.686869),
        4:(277.91,405.94,0,119.48,199.9,.004,.672175)}[p]
    return (.95,left,(right-left)/.3,y0,bottom,(top-bottom)/step,w,.95,1.25)


def compare(figs):
    rows = []
    for key,pts in figs.items():
        x0,u0,sx,y0,v0,sy,w,start,end = axes(key)
        if key.startswith('sl'):
            def value(r):
                return width(r,float(key[2:]))
        else:
            p = int(key[-1])
            def value(r):
                if r>=2 and p>1:
                    return 0.
                return error(p,r)
            n = spectrum(p,TARGET[p],0,1)[0]
            # At the GMEMS PPT boundary both E_N vanish. Approach from above.
            start = max(start,entropy(p,(1+n*n)/2)/TARGET[p]+1e-10)
        for u,v in pts:
            x,y = x0+(u-u0)/sx,y0+(v-v0)/sy
            def dist(t):
                return np.hypot(sx*(x-t),sy*(y-value(t)))
            lo,hi = max(start,x-3/sx),min(end,x+3/sx)
            if key.startswith('sl'):
                # The mismatch can greatly exceed a stroke. Search the full p axis.
                scan = np.linspace(1.,8.,281)
                center = min(scan,key=dist)
                lo,hi = max(start,center-.025),min(end,center+.025)
            near = minimize_scalar(dist,bounds=(lo,hi),method="bounded",options={"xatol":1e-13})
            length = min(near.fun,dist(lo),dist(hi))
            raw = value(x) if start<=x<=end else np.nan
            rows.append(dict(curve=key,x=x,ref=y,calc=raw,diff=raw-y,dist=length,half=w/2,
                             passed=length<=w/2))
    return rows


def partition():
    rows = []
    for p,sp in TARGET.items():
        for a in np.linspace(1.01,10,91):
            gl = np.sqrt(2*a*a-1)
            gm = np.sqrt(2*a-1)
            # GLEMS at its PPT boundary has c_minus=0.
            lo = old.cm_from_standard(a,a,np.sqrt(a*a-2+1/(a*a)),0.)
            hi = old.cm_from_standard(a,a,a-1,1-a)
            u,v,t = old.sympl_and_pt_min(lo)
            i,j,z = old.sympl_and_pt_min(hi)
            left,right = entropy(p,gl),entropy(p,gm,gm)
            rows.append(dict(p=p,a=a,local=entropy(p,a),GL_PPT=left,GM_PPT=right,
                             product=entropy(p,a,a),width=right-left,
                             residual=max(abs(t-1),abs(z-1),abs(entropy(p,max(u,1.),v)-left),
                                          abs(entropy(p,i,j)-right))))
    return rows


def plot(out,cloud,figures,certificate):
    import matplotlib.pyplot as plt
    fig,axs = plt.subplots(2,2,figsize=(10.8,7.5),layout='constrained')
    ax,bx,cx,dx = axs.flat
    ax.scatter(*cloud,s=.18,alpha=.25,c='#205daa',linewidths=0)
    sl = np.linspace(0,.999,900)
    ax.plot(sl,entropy(1,1/(1-sl)),color='#b04e32')
    v = 1/np.sqrt(1-sl)
    ax.plot(sl,entropy(1,v,v),color='#b04e32')
    ax.set(xlabel='Linear entropy',ylabel='Von Neumann entropy',ylim=(0,5),title='Fig. 1  |  20,000 two-mode states')
    colors = ('#3567a2','#ad4e31','#317258','#955786')
    for p,c in zip(TARGET,colors):
        key = 'inset'+str(p) if p>2 else 'main'+str(p)
        axis = cx if p>2 else bx
        r = np.linspace(.95,1.25,241) if p>2 else np.linspace(.68,1.999,320)
        axis.plot(r,[error(p,t) for t in r],color=c,label=f'p = {p}')
        points = [(v['x'],v['ref']) for v in figures if v['curve']==key]
        axis.scatter(*zip(*points),s=12,edgecolors=c,facecolors='none',linewidths=.6)
    bx.set(title='Fig. 9  |  Endpoints and EPS vertices',ylim=(-.02,1.04))
    cx.set(title='Fig. 9  |  Endpoint error near crossings')
    for axis in (bx,cx):
        axis.set(xlabel='Marginal / global entropy',ylabel='Relative error')
        axis.legend(frameon=False)
    a = float(certificate['a'])
    edge = max(float(certificate['spectra'][k]['en']) for k in ('GMEMS','GLEMS'))
    pairs = [spectrum(4,1/6,0,u) for u in np.linspace(0,1,251)]
    dx.plot([x*y for x,y in pairs],[(en(a,a,x,y)-edge)*1e6 for x,y in pairs],c=colors[3])
    dx.axhline(0,color='0.5',ls='--')
    for k,v in certificate['spectra'].items():
        if k!='peak':
            xy = float(v['T']),(float(v['en'])-edge)*1e6
            dx.scatter(*xy,c='#20252b',s=16)
            dx.annotate(k,xy,xytext=(7,2) if k!='GMEMS' else (-52,2),textcoords='offset points')
    dx.set(xlabel='Product of symplectic eigenvalues',ylabel='Excess over endpoints (micro-nats)',
           title='Counterexample  |  p = 4, a = b = 1.419',ylim=(-6,36))
    fig.savefig(out/'comparison.png',dpi=155)
    plt.close(fig)


def run(output,source=None,draw=False):
    out = output.parent
    out.mkdir(parents=True,exist_ok=True)
    figs = extract(source) if source else json.loads((BASE/'vertices.json').read_text())
    def save(path,data):
        path.write_text(json.dumps(data,indent=2,default=lambda v:v.item(),allow_nan=False)+'\n')
    save(out/'vertices.json',figs)
    curves = compare(figs)
    mixed,cloud = hierarchy()
    grid,regions = slices(),partition()
    certificate = certify()
    save(out/'counterexample.json',certificate)
    for name,rows in [('hierarchy',mixed),('curves',curves),('sections',grid),('regions',regions)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            w = csv.DictWriter(f,rows[0],lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    def summary(key):
        r = [v for v in curves if v['curve']==key]
        return dict(n=len(r),passed=sum(v['passed'] for v in r),max_dist=max(v['dist'] for v in r),
                    outside=sum(not np.isfinite(v['calc']) for v in r))
    def crossings(p):
        rows = [v for v in grid if v['p']==p]
        normal = [v for v in rows if v['key'].isdigit()]
        res = dict(n=len(normal),reversed=sum(v['gap']<0 for v in normal),
                   min_gap=min(v['gap'] for v in normal),max_gap=max(v['gap'] for v in normal),
                   err_at_one=error(p,1),max_over=max(v['overshoot'] for v in rows),
                   max_under=max(v['undershoot'] for v in rows))
        if p>2:
            meet = equal_s(p,TARGET[p],0)
            ratio = entropy(p,meet)/TARGET[p]
            peak = minimize_scalar(lambda t:-error(p,t),bounds=(ratio,1.999999),method='bounded')
            res.update(equal_s=meet,ratio=ratio,peak_r=peak.x,peak=-peak.fun,
                       near_limit=error(p,1.9999),tie_spread=max(v['spread'] for v in rows if v['key']=='equal'),
                       printed_gaps=[v['gap'] for v in rows if v['key']=='printed'])
        return res
    widths = np.array([r['width'] for r in regions]).reshape(4,-1)
    result = dict(seed=SEED,violate_hierarchy=sum(r['violations'] for r in mixed),purity=purity(),
                  fig2_at_p2=[width(2,v) for v in (.1,.5,.8)],fig2_at_p3=[width(3,v) for v in (.1,.5,.8)],
                  max_widths=widths.max(axis=1).tolist(),width_increases=(np.diff(widths,axis=0)>0).sum(),
                  ppt_residual=max(r['residual'] for r in regions),cm_count=len(grid)*33,
                  max_residual=max(r['max_residual'] for r in grid),curves={k:summary(k) for k in figs},
                  scan={p:crossings(p) for p in TARGET},excess=certificate['excess'])
    save(output,result)
    if draw:
        plot(out,cloud,curves,certificate)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,help='Unpacked v3 arXiv sources')
    parser.add_argument('--output',type=Path,default=BASE/'metrics.json')
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    run(args.output,args.source,args.plot)
