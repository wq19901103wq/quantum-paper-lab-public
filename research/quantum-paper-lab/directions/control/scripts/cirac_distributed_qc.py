"""Distributed phase estimation. Cirac et al., quant-ph/9803017v2, Figs. 2 and 3."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq, least_squares

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'results/cirac-node-costs-20261226'
YSCALE = {2:17.90345,3:154.41}


def cost_ratio_ideal(n, X, Y, Z):
    return ((2*n-3)*Y+(n-1)*X+n*Z)/(n*((n-1)*Y+n*Z))


def n_min_approx(X,Y,Z):
    return (2*Y+X+Z)/(Y+Z)


def exact_n_min_ideal(X,Y,Z):
    return next(i for i in range(2,math.ceil(n_min_approx(X,Y,Z))+3)
                if cost_ratio_ideal(i,X,Y,Z)<1)


def cost_ratio_noisy(n, P0, Y, Z, xn, gtc=0.):
    """Eqs. (18), (27). P0 is already the cost per pair."""
    return cost_ratio_ideal(n,P0,Y,Z)*np.exp(2*gtc*(n-1))/xn**2


def r1_dephasing(phi,phi1,n,gtc,eps):
    t = phi-phi1
    return (np.exp(2*gtc)-np.cos(t)**2)/(n*eps**2*np.sin(t)**2)


def r2_dephasing(phi,phi2,n,F,gtc,eps):
    t = n*(phi-phi2)
    return (np.exp(2*n*gtc)-F*F*np.cos(t)**2)/((n*eps*F)**2*np.sin(t)**2)


def repetitions(copies,k,contrast,theta,eps=.01):
    """Invert the binomial variance with a complex-step phase derivative."""
    def prob(delta):
        return (1-contrast*np.cos(theta+k*delta))/2
    slope = prob(1e-24j).imag/1e-24
    return prob(0)*(1-prob(0))/(copies*(eps*slope)**2)


def check_probabilities():
    errs, ratios = [], []
    for n in (2,3,6,10,90,420,1200):
        for deph in (0.,.0001,.002):
            for F in (1.,.999**(n-1)):
                for t in (.4,1.,np.pi/2):
                    r1 = repetitions(n,1,np.exp(-deph),t)
                    r2 = repetitions(1,n,F*np.exp(-n*deph),t)
                    errs.extend([abs(r1/r1_dephasing(t,0,n,deph,.01)-1),
                                 abs(r2/r2_dephasing(t/n,0,n,F,deph,.01)-1)])
                    if t==np.pi/2:
                        c1 = r1*(n+10*(n-1))
                        c2 = r2*(n+10*(n-1)+10*(n-2)+100*(n-1))
                        ratios.append(abs(c2/c1-cost_ratio_noisy(n,100,10,1,F,deph)))
    return dict(repetition_checks=len(errs),max_relative=max(errs),cost_checks=len(ratios),
                max_cost_abs=max(ratios))


def window(logcost, lower_bound, rate):
    """All integer advantages. For n>1/rate, the positive cost prefactor
    before exp(rate*(n-1))/n is increasing, hence no missed later window."""
    end = int(np.ceil(1/rate))+2
    while lower_bound(float(end)) < 0:
        end *= 2
    n = np.arange(2,end+1,dtype=float)
    mask = logcost(n)<0
    if not mask.any():
        return None
    lo,hi = map(int,n[mask][[0,-1]])
    assert hi-lo+1==mask.sum()
    return [lo,hi]


def purification():
    rows = []
    for scheme,U,last in [(1,.02,12),(1,2.,12),(1,200.,12),(2,None,15)]:
        for s in range(1,last+1):
            # Scheme 1: optimistic bounds only, epsilon_0=1 assumed. Scheme 2: linear b*s.
            fs = 1-.4*(2/3 if scheme==1 else .8)**s
            p0 = 2**(s-1)*U if scheme==1 else 1.5*s
            for gtc in (0.,.0001):
                for exact in (False,True):
                    def logcost(n):
                        logx = (n-1)*np.log(fs)
                        if exact:
                            # Fn=Fs^(n-1) is still an approximation.
                            logq = -n*np.log(2)
                            logx += np.log1p(-np.exp(logq-logx))-np.log1p(-np.exp(logq))
                        return np.log(cost_ratio_ideal(n,p0,10.,1.))+2*(gtc*(n-1)-logx)
                    # Conversion to x_n can only increase cost. Bound the tail
                    # with the cheaper, monotone large-n approximation.
                    rate = 2*(gtc-np.log(fs))
                    def bound(n):
                        return np.log(cost_ratio_ideal(n,p0,10.,1.))+rate*(n-1)
                    span = window(logcost,bound,rate)
                    row = dict(scheme=scheme,U=U,s=s,fs=fs,p0=p0,gtc=gtc,convert=exact,
                               lo=None,hi=None,before=None,first=None,last=None,after=None)
                    if span:
                        lo,hi = span
                        row.update(lo=lo,hi=hi,first=np.exp(logcost(lo)),last=np.exp(logcost(hi)),
                                   before=np.exp(logcost(lo-1)) if lo>2 else None,after=np.exp(logcost(hi+1)))
                    rows.append(row)
    return rows


def extract(source):
    figures = {}
    for fig,keys in [(2,['reference','X1000','X100']),(3,['dephasing','clean'])]:
        data = (source/f'fig{fig}.ps').read_text('latin1').split('closepath clip newpath\n0.5 w')[1]
        chunks = [c for c in re.split(r'\[ [^\n]*\] 0 d',data) if ' L\n' in c]
        for name,chunk in zip(keys,chunks,strict=True):
            points = re.findall(r'^([\d.]+) ([\d.]+) [mL]$',chunk,re.M)
            figures[name] = np.unique(np.array(points,float),axis=0).tolist()
    return figures


def coordinates(figures):
    pts = {}
    for key,rows in figures.items():
        u,v = np.array(rows).T
        if key in ('clean','dephasing'):
            pts[key] = ((u-32.0012)/.195004,1+(v-104.083)/YSCALE[3])
        else:
            pts[key] = ((u-32.0012)/1.80004,(v-65.3461)/YSCALE[2])
    return pts


def model(n,params,deph,variable):
    if variable:
        L,B,r,g = params
        P0 = 11*(L+B*np.log(n-1))
        Y,Z = 10.,1.
    else:
        k,L,r,g = params
        P0,Y,Z = L,k,1-k
    return cost_ratio_noisy(n,P0,Y,Z,np.exp(-r*(n-1)/2),g if deph else 0.)


def fit(pts,variable):
    def residual(par):
        return np.concatenate([(model(n[::2],par,k=='dephasing',variable)-v[::2])*YSCALE[3]
                               for k,(n,v) in pts.items() if k in ('clean','dephasing')])
    start = [70.,10.,.002,.0001] if variable else [.9,115.,.002,.0001]
    upper = [np.inf if variable else 1.,np.inf,.01,.005]
    opt = least_squares(residual,start,bounds=(0,upper),x_scale='jac')
    assert opt.success
    return opt.x


def comparison(figures):
    pts = coordinates(figures)
    rows = []
    summary = {}
    def compare(key,label,calc,fit=False):
        x,y = pts[key]
        scale = YSCALE[3 if key in ('clean','dephasing') else 2]
        err = calc-y
        for i,(n,ref,value,e) in enumerate(zip(x,y,calc,err)):
            rows.append(dict(curve=key,method=label,n=n,ref=ref,calc=value,diff=e,
                             display=e*scale,passed=abs(e*scale)<=.25,used=fit and i%2==0))
        summary[label+'_'+key] = dict(n=len(x),passed=(abs(err*scale)<=.25).sum(),
                                      raw_pass=(abs(err)<=1e-10).sum(),max_abs=max(abs(err)),
                                      max_ps=max(abs(err))*scale)
        if fit:
            summary[label+'_'+key].update(test_n=len(x[1::2]),test_pass=(abs(err[1::2]*scale)<=.25).sum(),
                                          test_max=max(abs(err[1::2]))*scale)

    compare('reference','ideal',np.ones_like(pts['reference'][0]))
    for X in (100,1000):
        key = f'X{X}'
        compare(key,'ideal',cost_ratio_ideal(pts[key][0],X,10,1))
        root = brentq(lambda n:cost_ratio_ideal(n,X,10,1)-1,2,1000)
        summary['ideal_'+key].update(root=root,integer=exact_n_min_ideal(X,10,1),
                                     approx=n_min_approx(X,10,1),root_residual=abs(cost_ratio_ideal(root,X,10,1)-1))
    curves = {k:CubicSpline(*pts[k]) for k in ('clean','dephasing')}
    summary['ps_roots'] = {k:f.solve(1.,extrapolate=False).tolist() for k,f in curves.items()}
    summary['polyline_roots'] = {}
    for k in curves:
        n,v = pts[k]
        indices = np.flatnonzero((v[:-1]-1)*(v[1:]-1)<0)
        summary['polyline_roots'][k] = [n[i]+(n[i+1]-n[i])*(1-v[i])/(v[i+1]-v[i]) for i in indices]
    # The first common point estimates gt_c. Test its rounded value on all vertices.
    n0,y0 = pts['clean'][0][0],pts['clean'][1][0]
    assert n0==pts['dephasing'][0][0]
    g = np.log(pts['dephasing'][1][0]/y0)/(2*(n0-1))
    summary['gtc_first'] = g
    for k in curves:
        n,v = pts[k]
        other = 'dephasing' if k=='clean' else 'clean'
        predicted = curves[other](n)*np.exp((-1 if k=='clean' else 1)*2*round(g,6)*(n-1))
        compare(k,'eq27',predicted)
    for var in (False,True):
        par = fit(pts,var)
        label = 'log' if var else 'fixed'
        summary[label] = dict(params=par.tolist(),Fs=np.exp(-par[2]/2))
        for k in curves:
            n,v = pts[k]
            deph = k=='dephasing'
            def fun(x):
                return model(x,par,deph,var)
            compare(k,label,fun(n),True)
            roots = [brentq(lambda x:fun(x)-1,*pair) for pair in ((90,400),(500,1200))]
            summary[label][k] = dict(roots=roots,integers=[math.ceil(roots[0]),math.floor(roots[1])])
    return rows,summary


def plot_curves(out,figures,stats):
    import matplotlib.pyplot as plt
    pts = coordinates(figures)
    fig,(ax,bx) = plt.subplots(1,2,figsize=(11,4),layout='constrained')
    colors = ['#196781','#ba4c24']
    for X,c in zip([100,1000],colors):
        n = np.linspace(3.,130,500)
        ax.plot(n,cost_ratio_ideal(n,X,10,1),color=c,label=f'X = {X}')
        ax.scatter(*pts[f'X{X}'],s=15,facecolors='none',edgecolors=c,linewidths=.8)
    ax.set(xlim=(0,132),ylim=(0,8.3),title='Fig. 2  |  Ideal channels',ylabel='Entangled / independent cost')
    for k,c in zip(('clean','dephasing'),colors):
        n = np.linspace(90.,1200,600)
        deph = k=='dephasing'
        bx.plot(n,model(n,stats['fixed']['params'],deph,False),ls=':',color=c,alpha=.8)
        bx.plot(n,model(n,stats['log']['params'],deph,True),color=c,
                label='Dephasing' if deph else 'No dephasing')
        bx.scatter(*pts[k],s=15,facecolors='none',edgecolors=c,linewidths=.8)
        lo,hi = stats['ps_roots'][k]
        y = .64 if deph else .58
        bx.plot([lo,hi],[y,y],lw=2,color=c,marker='|')
        bx.text(hi+20,y,f'{lo:.1f} to {hi:.1f}',va='center',color=c,fontsize=8)
    bx.set(xlim=(60,1220),ylim=(.5,1.72),title='Fig. 3  |  Effective cost vs fixed cost (dotted)')
    for axis in (ax,bx):
        axis.axhline(1,color='#555555',lw=.8,ls='--')
        axis.set_xlabel('Nodes')
        axis.legend(frameon=False)
    fig.savefig(out/'comparison.png',dpi=150)
    plt.close(fig)


def run(output,plot=False,source=None):
    out = output.parent
    out.mkdir(parents=True,exist_ok=True)
    figures = extract(source) if source else json.loads((BASE/'vertices.json').read_text())
    (out/'vertices.json').write_text(json.dumps(figures,separators=(',',':'))+'\n')
    rows,stats = comparison(figures)
    protocols = purification()
    for name,data in [('curves',rows),('windows',protocols)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            w = csv.DictWriter(f,data[0],lineterminator='\n')
            w.writeheader()
            w.writerows(data)
    stats['phase'] = check_probabilities()
    stats['schemes'] = {}
    for key,U in [('1_low',.02),('1',2.),('1_high',200.),('2',None)]:
        group = [v for v in protocols if v['U']==U and not v['convert'] and not v['gtc']]
        stats['schemes'][key] = [[r['s'],r['lo'],r['hi']] for r in group if r['lo']]
    if plot:
        plot_curves(out,figures,stats)
    output.write_text(json.dumps(stats,indent=2,allow_nan=False,default=lambda x:x.item())+'\n')
    return stats


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,help='Unpacked v2 arXiv sources')
    parser.add_argument('--output',type=Path,default=BASE/'metrics.json')
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    run(args.output,args.plot,args.source)
