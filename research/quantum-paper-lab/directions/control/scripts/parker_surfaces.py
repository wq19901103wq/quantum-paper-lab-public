"""Parker, Bose & Plenio v1. Reconstruct original meshes, then compare independent projections."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from math import exp, pi, sqrt
from pathlib import Path
import re

import numpy as np

import parker_cv_entanglement as original

BASE = Path(__file__).resolve().parents[1] / 'results/parker-surfaces-20261226'
SIGN = np.array([1., -1.])
WEIGHTS = np.sqrt([.3, .7])


def extract(folder, target):
    """Read MATLAB relative links, in PostScript stack order. No theoretical heights used."""
    with target.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['fig','i','j','X','Y','E','plane_Y','plane_E','half_width'])
        src = (folder/'ent.eps').read_text()
        lines = re.findall(r'^([\d \n-]+?) 28 MP stroke$', src, re.M)
        if len(lines) != 3:
            raise ValueError('Figure 1 paths')
        for j, ln in enumerate(lines):
            for i, (x,y) in enumerate(np.cumsum(np.fromstring(ln, dtype=int, sep=' ').reshape(-1,2)[::-1],axis=0)):
                if abs(x-(899+(i+3)*5358/30)) > 1:
                    raise ValueError('Figure 1 tick alignment')
                w.writerow([1,i,j,x,y,(4613-y)/845,None,None,3/845])
        for fig, name in [(2,'meow'),(4,'pur1'),(5,'pur2')]:
            if fig == 2:
                x0,y0,xi,yi,xj,yj,m,n,h,low = 3225,4613,3032,-821,-2326,-1069,30,20,2335,0.
            else:
                x0,y0,xi,yi,xj,yj,m,n,h,low = 899,4093,1961,520,3397,-300,10,10,3405,(.2 if fig==4 else .1)
            grid = [(x0+xi*i/m+xj*j/n,i,j) for i in range(m+1) for j in range(n+1)]
            pts = defaultdict(set)
            tri = re.findall(r'^([\d -]+) 3 MP$', (folder/(name+'.eps')).read_text(), re.M)
            if len(tri) != (1200 if fig==2 else 400):
                raise ValueError('triangle count')
            for row in tri:
                dx,dy,u,v,x,y = map(int,row.split())
                for a,b in ((x,y),(x+u,y+v),(x+u+dx,y+v+dy)):
                    [(z,i,j)] = [q for q in grid if abs(q[0]-a)<=1]
                    pts[i,j].add((a,b,y0+yi*i/m+yj*j/n-b))
            if len(pts)!=len(grid):
                raise ValueError('missing coordinates')
            unit = (1-low)/h
            mode = Counter(round(z) for pairs in pts.values() for _,_,z in pairs).most_common(1)[0][0]
            for (i,j), pairs in sorted(pts.items()):
                plane_y = plane_e = None
                if fig != 2:
                    [plane] = [p for p in pairs if round(p[2])==mode]
                    pairs.remove(plane)
                    plane_y, plane_e = plane[1], low+plane[2]*unit
                [(x,y,position)] = pairs
                w.writerow([fig,i,j,x,y,low+position*unit,plane_y,plane_e,3*unit])


def entropy(eigenvalues):
    p = eigenvalues[eigenvalues > 1e-14]
    p = p/p.sum()
    return float(-p@np.log2(p))


def spectrum(coeff, d=1):
    """Each mode lies in a span of at most two Gaussian packets with overlap s."""
    s = exp(-2*d*d)
    basis = np.array([[1.,s],[0.,sqrt(1-s*s)]])
    return entropy(np.linalg.svd(basis@coeff@basis.T,compute_uv=False)**2)


def initial(p,d):
    return spectrum(np.diag(np.sqrt([p,1-p])),d)


def cat_kernel(p,d):
    # Eqs. (31)–(33). Preserve the unnormalized trace, including exp(2d^2).
    x = np.linspace(-7,7,201)
    f = np.exp(-(x[:,None]-SIGN*d)**2)*np.sqrt([p,1-p])
    K = f @ np.array([[exp(2*d*d),1.],[1.,exp(2*d*d)]]) @ f.T
    K *= x[1]-x[0]
    trace = sqrt(pi/2)*(exp(2*d*d)+2*sqrt(p*(1-p))*exp(-2*d*d))
    return entropy(np.linalg.eigvalsh(K)),float(np.trace(K)/trace-1)


def coefficient(a,b,mu,d=1.,literal=False):
    j,k = SIGN[:,None],SIGN[None,:]
    u = 1+mu**2
    h = 2/(1+u**2)
    weight = 2*d*d*(1 if literal else -h)
    return np.outer(WEIGHTS,WEIGHTS)*np.exp(d*h*(b*(j+u*k)+1j*a*(u*j-k))+weight*np.eye(2))


def integral(a,b,mu,d=1.,limit=8,rate=20):
    """Eqs. (17)–(23). Integrate modes 2 and 3 after the inverse shift, before normalization."""
    t = np.arange(-limit*rate,limit*rate+1)/rate
    left = np.exp(-(t[:,None]+SIGN*d)**2)
    if mu:
        s = t.copy()
        right = (np.exp(-((s-b)/mu)**2) @
                 np.exp(-(s[:,None,None]+t[None,:,None]-SIGN*d)**2).reshape(len(s),-1))
        right = right.reshape(len(t),2)/rate
    else:
        right = np.exp(-(t[:,None]+b-SIGN*d)**2)
    phase = np.exp(-mu**2*t*t-2j*a*t)
    return np.outer(WEIGHTS,WEIGHTS)*(left.T @ (phase[:,None]*right))/rate


def eq47(a,b,d=1.):
    return np.outer(WEIGHTS,WEIGHTS)*np.array([
        [exp(-2*d*d+2*d*b),np.exp(2j*a*d)],
        [np.exp(-2j*a*d),exp(-2*d*d-2*d*b)]])


def spatial(coeff):
    x = np.linspace(-7,7,201)
    left = np.exp(-(x[:,None]-SIGN)**2)
    psi = left @ coeff @ left[::-1].T
    return entropy(np.linalg.eigvalsh(psi@psi.conj().T))


def gaussian(alpha,beta):
    """Keep the first 201-point calculation and every refinement."""
    exact = original.gaussian_entanglement_exact(alpha,beta)
    history = []
    for n in (100,200,400,800):
        val,tr,ref = original.gaussian_kernel_entanglement(alpha,beta,n,5/(alpha*beta*n))
        history.append(dict(points=2*n+1,E=val,delta=val-exact,trace_delta=tr-ref,
                            trace5=f'{tr:.5g}'==f'{ref:.5g}',entropy6=f'{val:.6g}'==f'{exact:.6g}'))
        if max(abs(val-exact),abs(tr-ref)) <= (1e-3 if n==100 else 1e-6):
            break
    return exact,history


def gaussian_swap(alpha,beta,mu):
    # Integrate the readout of mode 4. Then complete the square in mode 2.
    u,v = 1/alpha**2,1/(beta**2+mu**2)
    total = u+v+mu**2
    A,B,C = alpha**2+u-u*u/total,beta**2+v-v*v/total,u*v/total
    P = 2*(A*B/C**2-1)
    ref = original.gaussian_entanglement_exact(sqrt(P/2),1.)
    x = np.linspace(-10,10,321)[:,None]
    y = x.T
    results = []
    for a,b in ((0.,0.),(pi/2,1.),(-pi/2,-1.)):
        wave = np.exp(-alpha**2*x*x-beta**2*y*y-u*x*x-v*(y-b)**2+
                      (u*x+v*(y-b)-1j*a)**2/total)
        E = entropy(np.linalg.eigvalsh(wave@wave.conj().T))
        results.append(dict(a=a,b=b,E=E,delta=E-ref))
    return dict(alpha=alpha,beta=beta,mu=mu,P=P,expected=ref,
                p_delta=P-original.swap_P_gaussian(alpha,beta)[0] if mu==0 else None,
                gain=ref-min(original.gaussian_entanglement_exact(t,t) for t in (alpha,beta)),
                cases=results)


def projection_row(i,j,mu):
    a,b = (i-5)*pi/10,(j-5)/5
    u = 1+mu**2
    h = 2/(1+u**2)
    calc = coefficient(a,b,mu)
    projected = integral(a,b,mu)
    # Remove a common complex scalar, never the relative phase of a packet.
    overlap = np.vdot(calc,projected)/np.vdot(calc,calc)
    error = np.linalg.norm(projected-overlap*calc)/np.linalg.norm(projected)
    E = spectrum(projected)
    return dict(a_over_pi=(i-5)/10,b=b,mu=mu,E=E,amplitude_error=error,
                closed=spectrum(calc), spatial=spatial(projected),
                eq45=spectrum(coefficient(a,b,mu,literal=True)),eq47=spectrum(eq47(a,b)) if mu==0 else None,
                omit_phase_h=spectrum(coefficient(a/h,b,mu)),scale_by_u=spectrum(coefficient(a*u,b,mu)),
                sharp_phase=spectrum(abs(calc)*np.exp(1j*a*(SIGN[:,None]-SIGN[None,:]))))


def save(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def compare(rows,field='E'):
    errors = np.array([abs(r[field]-r['paper']) for r in rows])
    return dict(count=len(rows),matched=int(sum(e<=r['tol'] for r,e in zip(rows,errors))),
                max_error=errors.max(),worst_index=int(errors.argmax()))


def swaps(rows,mu):
    start, high = initial(.3,1.),initial(.5,1.)
    summary = {k:compare(rows,k) for k in ('E','eq45','omit_phase_h','scale_by_u','sharp_phase')}
    summary['plane'] = compare([dict(paper=r['plane'],E=start,tol=r['tol']) for r in rows])
    summary['paper'] = {}
    for field in ('paper','E','eq45','omit_phase_h'):
        def baseline(r):
            return r['plane'] if field=='paper' else start
        peak = max(rows,key=lambda r:r[field])
        summary[field].update(peak=peak[field],a_over_pi=peak['a_over_pi'],b=peak['b'],
                              gain=peak[field]-baseline(peak),above_balanced=peak[field]-high,
                              above_quote=peak[field]-.881,
                              wins=sum(r[field]>baseline(r) for r in rows),over_high=sum(r[field]>high for r in rows))
    for field in ('closed','spatial','eq47'):
        if field!='eq47' or mu==0:
            summary[field+'_max_delta'] = max(abs(r['E']-r[field]) for r in rows)
    summary['coefficient_error'] = max(r['amplitude_error'] for r in rows)
    summary['reversals'] = [dict(a_over_pi=r['a_over_pi'],b=r['b'],model_gain=r['E']-start,
                                 paper_gain=r['paper']-r['plane'])
                            for r in rows if (r['E']>start)!=(r['paper']>r['plane'])]
    summary['origin'] = next(r for r in rows if r['a_over_pi']==r['b']==0)
    for r in summary['reversals']:
        refined = spectrum(integral(pi*r['a_over_pi'],r['b'],mu,limit=10,rate=40))
        r['refined_gain'] = refined-start
    return summary


def run(output, eps_dir=None):
    folder = output.parent
    folder.mkdir(exist_ok=True,parents=True)
    source = BASE/'points.csv'
    if eps_dir:
        source = folder/'points.csv'
        extract(eps_dir,source)
    groups = defaultdict(list)
    history = []
    with source.open() as f:
        for r in csv.DictReader(f):
            fig,i,j = (int(r[k]) for k in ('fig','i','j'))
            common = dict(figure=fig,i=i,j=j,paper=float(r['E']),tol=float(r['half_width']))
            if fig==1:
                alpha = (i+3)/10
                beta = alpha*2**(j-1)
                exact,stages = gaussian(alpha,beta)
                row = dict(alpha=alpha,beta=beta,E=stages[-1]['E'],exact=exact,
                           printed35=-stages[-1]['E'],delta=stages[-1]['delta'])
                history.extend(dict(alpha=alpha,beta=beta,**stage) for stage in stages)
            elif fig==2:
                d,p = i/20,j/20
                E,tr = cat_kernel(p,d)
                row = dict(d=d,p=p,E=E,exact=initial(p,d),trace_delta=tr)
            else:
                row = dict(plane=float(r['plane_E']),**projection_row(i,j,(fig-4)/2))
            groups[fig].append(dict(**common,**row,figure_delta=row['E']-common['paper']))
    for fig,rows in groups.items():
        save(folder/f'fig{fig}.csv',rows)
    save(folder/'gaussian-grid.csv',history)
    first = [r for r in history if r['points']==201]
    last = list({(r['alpha'],r['beta']):r for r in history}.values())
    gauss = dict(figure=compare(groups[1]),analytic=compare(groups[1],'exact'))
    for name,rows in [('first',first),('last',last)]:
        gauss[name] = dict(count=len(rows),trace5=sum(r['trace5'] for r in rows),
                           entropy6=sum(r['entropy6'] for r in rows),max_points=max(r['points'] for r in rows),
                           trace_error=max(abs(r['trace_delta']) for r in rows),
                           entropy_error=max(abs(r['delta']) for r in rows),
                           failed=sum(max(abs(r['trace_delta']),abs(r['delta']))>1e-3 for r in rows))
    gauss['precision_diagnostic'] = []
    for r in last:
        if not r['entropy6']:
            a,b,n = r['alpha'],r['beta'],r['points']-1
            E = original.gaussian_kernel_entanglement(a,b,n,5/(a*b*n))[0]
            exact = original.gaussian_entanglement_exact(a,b)
            gauss['precision_diagnostic'].append(dict(alpha=a,beta=b,points=2*n+1,E=E,
                                                       delta=E-exact,entropy6=f'{E:.6g}'==f'{exact:.6g}'))
    gauss['swap'] = [gaussian_swap(a,b,m) for a in (.5,.75,1.) for b in (.5,.75,1.) for m in (0.,.5)]
    cat = groups[2]
    table = np.array([r['E'] for r in cat]).reshape(31,21)
    far = [dict(p=j/20,E=cat_kernel(j/20,5)[0],H=entropy(np.array([j,20-j]))) for j in range(21)]
    source_cat = dict(figure=compare(cat),max_error=max(abs(r['E']-r['exact']) for r in cat),
                      trace_error=max(abs(r['trace_delta']) for r in cat),
                      balanced_max=bool((np.argmax(table[1:],axis=1)==10).all()),
                      increasing=bool((np.diff(table[:,1:-1],axis=0)>0).all()),
                      far=far,far_max_error=max(abs(r['E']-r['H']) for r in far),
                      input=initial(.3,1),balanced=initial(.5,1),quoted=.881,delta=initial(.5,1)-.881)
    branches = [dict(d=d,before=initial(.3,d),after=spectrum(eq47(0.,0.,d),d),
                     old=original.swapped_cat_entanglement_a0b0(sqrt(.3),d))
                for d in (1.,1.5,2.,3.,5.)]
    f4,f5 = swaps(groups[4],0),swaps(groups[5],.5)
    checks = dict(gaussian=gauss['last']['failed']==0 and gauss['figure']['matched']==84,
                  gaussian_swap=all(r['gain']<0 and abs(r['p_delta'] or 0)<1e-9 and
                                    all(abs(c['delta'])<1e-9 for c in r['cases']) for r in gauss['swap']),
                  cat=source_cat['figure']['matched']==651 and source_cat['balanced_max'] and
                      source_cat['increasing'] and max(source_cat[k] for k in ('max_error','far_max_error','trace_error'))<1e-9,
                  projection=all(max(g['coefficient_error'],g['closed_max_delta'],g['spatial_max_delta'])<1e-9
                                 for g in (f4,f5)) and f4['eq47_max_delta']<1e-9,
                  gain_both=all(g['E']['above_balanced']>0 and g['plane']['matched']==121 for g in (f4,f5)),
                  reduced_peak=f5['E']['peak']<f4['E']['peak'],
                  same_branches=not f4['reversals'] and not f5['reversals'],
                  surfaces=all(g['E']['matched']==121 for g in (f4,f5)),
                  balanced_reference=abs(source_cat['delta'])<=.0005)
    result = dict(paper_reproduced=all(checks.values()),checks=checks,gaussian=gauss,cat=source_cat,
                  figure4=f4,figure5=f5,zero_branch=branches)
    output.write_text(json.dumps(result,indent=2,allow_nan=False,default=lambda v:v.item())+'\n')
    return result


def plot(path):
    """Show the signed gain in the same coordinates for each account of Figure 5."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    from matplotlib.patches import Rectangle

    with path.with_name('fig5.csv').open() as f:
        grid = list(csv.DictReader(f))
    def mat(key):
        return np.array([float(r[key]) for r in grid]).reshape(11,11)
    before = initial(.3,1.)
    paper = mat('paper')-mat('plane')
    direct = mat('E')-before
    diagnostic = mat('omit_phase_h')-before
    mismatch = (direct>0)!=(paper>0)
    fig, axes = plt.subplots(1,3,figsize=(11,4.7))
    fig.subplots_adjust(left=.065,right=.985,bottom=.305,top=.793,wspace=.16)
    fig.text(.065,.922,'Cat-state swapping    /    Figure 5',size=16,weight='bold',color='#102a43')
    fig.text(.065,.867,'d = 1     |     μ = 0.5     |     Input entanglement = 0.837251 ebit',size=10)
    for ix,(ax,data,label) in enumerate(zip(axes,[paper,direct,diagnostic],
                                    ['Preprint grid','Gate integral','Phase without h (diagnostic)'])):
        im = ax.imshow(data,origin='lower',interpolation='none',aspect='auto',cmap='RdBu',
                       norm=TwoSlopeNorm(vmin=-.6,vcenter=0,vmax=.14))
        ax.set_title(f'{label}    {np.sum(data>0)}/121',fontsize=10,loc='left')
        ax.set_xticks([0,5,10],['−1','0','1'])
        ax.set_xlabel('b',labelpad=1)
        ax.set_yticks([0,5,10],['−0.5','0','0.5'] if ix==0 else [])
        if ix==0:
            ax.set_ylabel('a / π')
        for i,j in np.argwhere(mismatch):
            ax.add_patch(Rectangle((j-.48,i-.48),.96,.96,fill=False,ec='#101522',lw=1.5))
    cb = fig.colorbar(im,cax=fig.add_axes([.067,.142,.91,.033]),orientation='horizontal',
                      ticks=[-.6,-.4,-.2,0,.05,.1,.14])
    cb.ax.tick_params(labelsize=9)
    fig.text(.067,.032,'Gain in ebits. Blue indicates purification. Outlined cells change sign between the preprint grid and gate integral.',size=10)
    fig.savefig(path.with_name('gain.png'),dpi=150)
    plt.close(fig)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--eps-dir',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    print(run(args.output,args.eps_dir)['checks'])
    if args.plot:
        plot(args.output)
