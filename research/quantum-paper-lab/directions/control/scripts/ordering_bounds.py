"""Adesso & Illuminati, quant-ph/0506124v2. Vacuum I, logarithms in nats."""
import argparse
import base64
import csv
import json
from pathlib import Path
import re

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.spatial import cKDTree

import adesso_gaussian_ordering as old
from wolf_fiber import rim

BASE = old.ROOT/'results/ordering-bounds-20261226'
SEED = 20261226
TOL = 1e-10


def pt(a, b, q, p):
    det = (a*b-q*q)*(a*b-p*p)
    delta = a*a+b*b-2*q*p
    return np.sqrt(2*det/(delta+np.sqrt(np.maximum(0, delta**2-4*det))))


def lower(x):
    return x/(1+np.sqrt(1-x*x))


def pure_nu(m):
    return 1/(np.sqrt(m)+np.sqrt(np.maximum(0, m-1)))


def switch(s, d):
    return np.sqrt(((4*s*s+1)*d*d+s*s+4*s*abs(d)*np.sqrt((s*s+1)*d*d+s*s))/(s*s+d*d))


def glems(s, d, g, printed=False):
    """Eq. (39). Eq. (37) assigns the interior solution to LOW g."""
    if g >= np.sqrt(2*(s*s+d*d)-1):
        return 1.
    if (g < switch(s, d)) != printed:
        return 16*s*s*d*d/(g*g-1)**2 if g != 1 else np.nan
    delta = ((g-1)**2-4*d*d)*((g+1)**2-4*d*d)*((g-1)**2-4*s*s)*((g+1)**2-4*s*s)
    return (-g**4 + 2*(2*d*d+2*s*s+1)*g*g -
            (4*d*d-1)*(4*s*s-1)-np.sqrt(max(0., delta)))/(8*g*g)


def eq37(a, b, q, p, g):
    D = a*b-p*p
    A, B = q*D+p, q*D-p
    def m(x):
        return 1+(A*x+B)**2/(2*D*((g*g-1)*x+g*g+1))
    return min(m(-1), m(1), minimize_scalar(m, bounds=(-1, 1), method="bounded").fun)


def printed29(a, b, q, p):
    """Both printed coefficients, including 2 c_+ c_+. Also test GMEMS."""
    D = a*b-p*p
    h = np.sqrt((a-b*D)*(b-a*D))
    K = (2*a*b*p**3+(a*a+b*b)*q*p*p+((1-2*b*b)*a*a+b*b)*p-a*b*(a*a+b*b-2)*q)/h
    J = (a*a-b*b)*np.sqrt(max(0., 1-((q*D+p)/h)**2))
    def m(t):
        return 1+(q*D-p+h*np.cos(t))**2/(2*D*(a*a+b*b+2*q*q)-K*np.cos(t)+J*np.sin(t))
    angles = np.arange(256)*np.pi/128
    k = np.argmin(m(angles))
    return minimize_scalar(m, bounds=((k-1)*np.pi/128, (k+1)*np.pi/128), method="bounded").fun


def wolf_m(cm):
    return np.linalg.det(rim(*cm)[1][:2,:2])


def optimum(a, b, q, p):
    """Vectorized minimum of f^2/D on the Wolf ellipse. Return sqrt(m-1)."""
    P = a*b-p*p
    # X = inv(Cp) + L u u' L', u=(cos theta,sin theta), LL'=Cq-inv(Cp).
    l = np.sqrt(a-b/P)
    k = (q+p/P)/l
    j = np.sqrt(np.maximum(0, b-a/P-k*k))
    # f=X12 and D=det X are affine in v=(cos 2theta,sin 2theta).
    r, s = l*k/2, l*j/2
    f0 = r-p/P
    h1 = (a*l*l+2*p*l*k+b*k*k)/P
    h2 = b*j*j/P
    d0, w, z = 1/P+(h1+h2)/2, (h1-h2)/2, (p*l+b*k)*j/P
    # f^2/D >= 2 t f - t^2 D. Minimize RHS over v, adjust t to f(v)/D(v).
    left = np.zeros_like(f0)
    right = (f0+np.hypot(r,s))/(d0-np.hypot(w,z))
    for _ in range(60):
        t = (left+right)/2
        x, y = t*w-2*r, t*z-2*s
        norm = np.hypot(x,y)
        x, y = x/norm, y/norm
        f, D = f0+r*x+s*y, d0+w*x+z*y
        small = f > t*D
        left, right = np.where(small,t,left), np.where(small,right,t)
    # Global gap from the feasible X to the minimum of the linear minorant.
    score = f/np.sqrt(D)
    gap = (f-t*D)**2/D
    if not (np.all(np.isfinite(score)) and np.all(score >= 0) and gap.max() < 1e-12):
        raise ArithmeticError((score.min(), gap.max()))
    return score, gap.max()


def sample(u):
    s = 1.05+8.95*u[:,0]
    d = (2*u[:,1]-1)*.95*(s-1)
    a, b = s+d, s-d
    v = u[:,3]  # (lambda+1)/2
    t = v/(2-v)
    g_max = np.sqrt(a*a+b*b-1+2*t*a*b+t*t)-t
    g = (1-u[:,2])*(1+2*abs(d))+u[:,2]*g_max
    ab = a*b
    cc = v*(g-ab)+(1-v)*(g*g+1-a*a-b*b)/2
    plus = np.sqrt(np.maximum(0,(ab+cc)**2-g*g)/ab)
    minus = np.sqrt(((ab-cc)**2-g*g)/ab)
    return a,b,(plus+minus)/2,(plus-minus)/2


def million():
    rng = np.random.default_rng(SEED)
    rows, first = [], None
    for i in range(20):
        cm = sample(rng.random((50000,4)))
        a,b,q,p = cm
        x = pt(*cm)
        physical = pt(a,b,q,-p)
        assert np.all((physical >= 1-TOL) & (x < 1) & (a*b > q*q) & (a*b > p*p))
        score, gap = optimum(*cm)
        y = 1/(np.hypot(1,score)+score)
        if i == 0:
            first = x,y
        above, below = x-y, y-lower(x)
        idx = [above.argmin(), below.argmin()]
        check = max(abs(1+score[k]**2-wolf_m([v[k] for v in cm]))/(1+score[k]**2)
                    for k in list(range(10))+idx)
        rows.append(dict(batch=i, count=len(x), min_physical=physical.min(), max_gap=gap,
                         max_rel_wolf=check, min43=above.min(), min46=below.min(),
                         worst43=idx[0], worst46=idx[1], violations43=(above < -TOL).sum(),
                         violations46=(below < -TOL).sum(), xmin=x.min(), xmax=x.max()))
    return rows, first


def gmems_cm(s,d,g):
    q = np.sqrt(s*s-d*d-g)
    return s+d,s-d,q,-q


def branches():
    rows = []
    for s in (1.25, 2., 3., 4., 5.):
        for d in (s-1)*np.arange(-7,8)/8:
            lo, mid, hi = 1+2*abs(d), switch(s,d), np.sqrt(2*(s*s+d*d)-1)
            for g in np.unique(np.r_[np.linspace(lo,mid,5),np.linspace(mid,hi,9)]):
                cm = old.cm_params(s,d,g,-1.)
                gm = gmems_cm(s,d,g)
                ref, ref_gm = wolf_m(cm), wolf_m(gm)
                literal = glems(s,d,g,True)
                diff = abs(literal/ref-1)
                rows.append(dict(s=s,d=d,g=g,g0=mid,printed39=literal,printed_error=diff,
                                 printed_pass=np.isfinite(diff) and diff<=1e-6,
                                 derived=glems(s,d,g),wolf=ref,derived_error=abs(glems(s,d,g)/ref-1),
                                 eq37_error=abs(eq37(*cm,g)/ref-1),eq41=old.gmems_opt_m(s,d,g),
                                 wolf_gm=ref_gm,eq41_error=abs(old.gmems_opt_m(s,d,g)/ref_gm-1)))
    return rows


def crossing(s,d):
    lo, hi = 1+2*abs(d), np.sqrt(2*(s*s+d*d)-1)
    if d == 0 or lo >= hi:
        return lo
    return brentq(lambda g: old.gmems_opt_m(s,d,g)-glems(s,d,g),switch(s,d),hi)


def surfaces():
    rows = []
    for s in np.linspace(1,5,17):
        for d in np.arange(-min(2,s-1), min(2,s-1)+.01, .125):
            lo, hi = 1+2*abs(d), np.sqrt(2*(s*s+d*d)-1)
            root = crossing(s,d)
            def gaps(g):
                gm, gl = gmems_cm(s,d,g), old.cm_params(s,d,g,-1.)
                return wolf_m(gm)-wolf_m(gl), pt(*gl)-pt(*gm)
            rec = dict(s=s,d=d,physical=lo,equal=root,separable=hi)
            if lo < root < hi:
                rec['root_error'] = abs(gaps(root)[0])
                rec['m_below'],rec['pt_below'] = gaps((lo+root)/2)
                rec['m_above'],rec['pt_above'] = gaps((root+hi)/2)
            rows.append(rec)
    return rows


def old_grid():
    counts = dict(unphysical=0,separable=0,coexistence=0,inverted=0,preserved=0,equal=0)
    for b in np.linspace(1.,5.,33):
        s, d = (5+b)/2, (5-b)/2
        for g in np.linspace(1.,30.,121):
            if not 1+2*d <= g <= 5*b:
                key = 'unphysical'
            elif g >= 2*s-1:
                key = 'separable'
            elif g >= np.sqrt(2*(s*s+d*d)-1):
                key = 'coexistence'
            elif g == 1+2*d:
                key = 'equal'
            else:
                key = 'inverted' if old.gmems_opt_m(s,d,g)<glems(s,d,g) else 'preserved'
            counts[key] += 1
    return counts


def fixed_pt():
    rows, limits = [], []
    for x in np.arange(1,20)/20:
        for scale in (1.5,3,10,100):
            s = (1+x*x)/(2*x)*scale
            end = (2*x*s-x*x-1)/2
            m44 = (2*s/(1-x*x+2*x*s))**2
            for u in np.arange(17)/16:
                d = u*end
                gg = 2*x*s-x*x
                gl = x*np.sqrt((4*(s*s+d*d)-1-x*x)/(1+x*x))
                if u == 1:
                    gl = gg = 2*d+1
                # The common endpoint is GMEMMS. Avoid false splitting by sqrt(roundoff).
                mg = old.gmems_opt_m(s,d,gg) if u<1 else (s/(1+d))**2
                ml = glems(s,d,gl)
                rows.append(dict(x=x,s=s,u=u,d=d,g_gm=gg,g_gl=gl,m_gm=mg,m_gl=ml,m44=m44,
                                 max_excess=max(mg,ml)-m44,margin46=min(pure_nu(ml),pure_nu(mg))-lower(x),
                                 margin43=x-max(pure_nu(ml),pure_nu(mg))))
        for factor in (1,10,100,1e4,1e8):
            s = (1+x*x)/(2*x)*factor
            limits.append(dict(x=x,s=s,m=(2*s/(1-x*x+2*x*s))**2,limit=1/x**2))
    return rows, limits


def raster(path):
    data = path.read_bytes().split(b"\ndoNimage\n")[1].split(b"~>")[0]
    stream = iter(base64.a85decode(data.strip()+b"~>", adobe=True))
    raw = bytearray()
    for n in stream:
        if n == 128:
            break
        if n < 128:
            raw.extend(next(stream) for _ in range(n+1))
        else:
            raw.extend([next(stream)]*(257-n))
    return np.frombuffer(raw, np.uint8).reshape(339, 550, 3).astype(int)


def extract(source):
    lines = (source/"gemorder2d.eps").read_text("latin1").splitlines()
    out = {}
    for key, chunk in [('order',lines[733:734]),('GLEMS',lines[752:846]),('GMEMS',lines[846:954])]:
        out[key] = sorted(set((int(x),int(y)) for x,y in
                              re.findall(r"(\d+) (\d+) [MI]\b", "\n".join(chunk))))
    pix = raster(source/"cvfrank_low.eps")
    red, green, blue = pix.T
    out["red"] = []
    out["blue"] = []
    for i, (r,b) in enumerate(zip((red==255)&(green==0)&(blue==0), (red==0)&(green==0)&(blue==191))):
        starts = np.flatnonzero(np.diff(np.r_[False,r,False])).reshape(-1,2)
        out['red'].extend([i,int(y),int(z)-1] for y,z in starts)
        if b.any():
            j = np.flatnonzero(b)
            out['blue'].append([i,int(j.min()),int(j.max())])
    data = (source/"geofvslone.eps").read_text("latin1").split("newpath\n.8 0 0 r\n.007 w\n")[1]
    for key, chunk in zip(['solid','dashed'],data.split('\ns\n')):
        out[key] = [[float(x),float(y)] for x,y in re.findall(r'^([.\d]+) ([.\d]+) [mL]$',chunk,re.M)]
    return out


def entropy(x):
    return old.formation_bits(x)*np.log(2)


def compare(fig):
    rows = []
    for name, points in fig.items():
        if name in ('order','GLEMS','GMEMS'):
            for u,v in points:
                b, g = 1+4*(u-1254)/2569, 1+8*(4483-v)/2558
                s, d = (5+b)/2, (5-b)/2
                expected = {'order':crossing, 'GLEMS':lambda s,d:np.sqrt(2*(s*s+d*d)-1),
                            'GMEMS':lambda s,d:2*s-1}[name](s,d)
                err = (expected-g)*2558/8
                tol = (3 if name=='order' else 1)*5.707/2
                rows.append(dict(curve=name,x=b,ref=g,calc=expected,diff=expected-g,
                                 display=err,tol=tol,passed=abs(err)<=tol))
        elif name in ('solid','dashed'):
            for u,v in points:
                en, e = (u-.0238095)/.238095, (v-.0147151)/.136669
                x = np.exp(-en)
                y = entropy(x if name=='solid' else lower(x))
                rows.append(dict(curve=name,x=en,ref=e,calc=y,diff=y-e,display=(y-e)*.136669,
                                 tol=.0035,passed=abs(y-e)*.136669<=.0035))
        else:
            # Raster ticks (85,283) .. (529,9). Use normal distance even at a vertical tangent.
            t = np.linspace(0,1,100001)
            x = 2*t/(1+t*t)
            tree = cKDTree(np.vstack([np.c_[85+444*x,283-274*t],np.c_[85+444*t,283-274*t]]))
            for i,j,k in points:
                if name=='red':
                    dist, idx = tree.query([i,(j+k)/2])
                    ref, calc = (283-(j+k)/2)/274, t[idx%len(t)]
                    key = 'red46' if idx<len(t) else 'red43'
                else:
                    # Only the outer envelope of the blue ink, not the underlying points.
                    xx = (i-85)/444
                    dist = 274*max(0, (283-j)/274-xx,lower(xx)-(283-k)/274)
                    key, ref, calc = 'blue',0.,dist/274
                rows.append(dict(curve=key,x=(i-85)/444,ref=ref,calc=calc,diff=calc-ref,
                                 display=dist,tol=2,passed=dist<=2))
    return rows


def draw(out, cloud, rows):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,3,figsize=(13,4),layout="constrained")
    ax, scatter, ef = axes
    b = np.linspace(1,5,201)
    roots = [crossing((5+t)/2,(5-t)/2) for t in b]
    ax.fill_between(b,6-b,roots,color="#e8a963",alpha=.6,label="Inverted")
    ax.plot(b,roots,color="#924a18")
    ax.plot(b, np.sqrt(24+b*b),ls="--",color="#207877",label="GLEMS PPT")
    ax.plot(b,4+b,ls="-.",color="#345882",label="GMEMS PPT")
    ax.fill_between(b,np.minimum(9,5*b),9,color="0.84")
    ax.fill_between(b,1,6-b,color="0.84")
    ax.set(xlabel="b",ylabel="g",title="Extremal ordering at a = 5",xlim=(1,5),ylim=(1,9))
    ax.legend(frameon=False,fontsize=8,loc="upper left")
    scatter.scatter(*cloud,s=.25,alpha=.15,c="#225e8f",linewidths=0)
    t = np.linspace(0.,1.,1001)
    scatter.plot(t,t,c="#ae5227")
    scatter.plot(2*t/(1+t*t),t,c="#ae5227")
    scatter.set(xlabel="PT minimum",ylabel="Optimal pure PT minimum",title="First 50,000 of 1,000,000")
    en = 4*t
    x = np.exp(-en)
    ef.plot(en,list(map(entropy,x)),c="#924a18",label="Symmetric")
    ef.plot(en,list(map(entropy,lower(x))),c="#345882",ls="--",label="GMEMMS limit")
    for name in ['order','GLEMS','GMEMS','solid','dashed']:
        pts = [(r['x'],r['ref']) for r in rows if r['curve']==name]
        target = ef if name in ('solid','dashed') else ax
        target.scatter(*zip(*pts),s=9,facecolors='none',edgecolors='k',linewidths=.5,
                       label="EPS" if name in ('order','solid') else None)
    ef.set(xlabel="Log negativity",ylabel="Gaussian EoF (nats)",title="Bounds at fixed negativity")
    ef.legend(frameon=False,fontsize=8)
    fig.savefig(out/'comparison.png',dpi=155)
    plt.close(fig)


def run(output, source=None, plot=False):
    out = output.parent
    out.mkdir(parents=True, exist_ok=True)
    figures = extract(source) if source else json.loads((BASE/'vertices.json').read_text())
    (out/'vertices.json').write_text(json.dumps(figures,separators=(',',':'))+'\n')
    fig = compare(figures)
    table, surface = branches(), surfaces()
    both = [r for r in surface if 'root_error' in r]
    fixed, limits = fixed_pt()
    batches, cloud = million()
    for name, rows in [('curves',fig),('branches',table),('surface',surface),('fixed',fixed),
                       ('limits',limits),('batches',batches)]:
        with (out/(name+'.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, dict.fromkeys(k for r in rows for k in r),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    random = np.random.default_rng(SEED).random((256,4))
    random[:,1] = .5
    sym = sample(random)
    score,_ = optimum(*sym)
    sep = []
    for b in np.linspace(1,5,41):
        s,d = (5+b)/2,(5-b)/2
        sep.extend([pt(*gmems_cm(s,d,2*s-1)),pt(*old.cm_params(s,d,np.sqrt(24+b*b),-1))])
    def curve(name):
        rows = [r for r in fig if r['curve']==name]
        return dict(n=len(rows), passed=sum(r['passed'] for r in rows),
                    max_display=max(abs(r['display']) for r in rows), max_abs=max(abs(r['diff']) for r in rows))
    def printed(cm):
        return dict(eq29=printed29(*cm),wolf=wolf_m(cm))
    m_gl = np.array([r['m_gl'] for r in fixed]).reshape(-1,17)
    m_gm = np.array([r['m_gm'] for r in fixed]).reshape(-1,17)
    curvature = np.diff(m_gl,n=2)
    i,j = np.unravel_index(curvature.argmin(),curvature.shape)
    triple = fixed[17*i+j:17*i+j+3]
    errors = []
    for ii,jj in zip(*np.where(curvature < -TOL)):
        values = []
        for row in fixed[17*ii+jj:17*ii+jj+3]:
            a,b,q,p = old.cm_params(row['s'],row['d'],row['g_gl'],-1.)
            values.append(wolf_m((a,b,q,p)))
            errors.append([pt(a,b,q,p)-row['x'], values[-1]/row['m_gl']-1, pt(a,b,q,-p)-1])
        assert np.diff(values,n=2)[0] < -TOL
    mins = np.array([r['m'] for r in limits]).reshape(-1,5)
    result = dict(
        grid=old_grid(),eq29_s3_d1_g3_4=dict(gmems=printed(gmems_cm(3,1,3.4)),
                                            glems=printed(old.cm_params(3,1,3.4,-1))),
        opt=dict(n=len(table),literal39_pass=sum(r['printed_pass'] for r in table),
                 undefined=sum(not np.isfinite(r['printed39']) for r in table),
                 literal_max_rel=max(r['printed_error'] for r in table if np.isfinite(r['printed39'])),
                 **{k:max(r[k] for r in table) for k in ('eq37_error','derived_error','eq41_error')}),
        surface=dict(n=len(surface),interior=len(both),max_root_gap=max(r['root_error'] for r in both),
                     both_signs=sum(r['m_below']<0<r['m_above'] and min(r['pt_above'],r['pt_below'])>0
                                    for r in both),ppt_max_abs=max(abs(np.array(sep)-1))),
        figures={k:curve(k) for k in sorted(set(r['curve'] for r in fig))},
        fixed=dict(n=len(fixed),max_excess=max(r['max_excess'] for r in fixed),
                   endpoint_max_abs=max(max(abs(r[k]-r['m44']) for k in ['m_gl','m_gm'])
                                        for r in fixed if r['u']==1),
                   min43=min(r['margin43'] for r in fixed),min46=min(r['margin46'] for r in fixed),
                   min_step_gl=np.diff(m_gl).min(),min_step_gm=np.diff(m_gm).min(),
                   nonconvex=(curvature < -TOL).sum(),min_curvature=curvature.min(),
                   triple_max_errors=np.max(np.abs(errors),axis=0).tolist(),
                   example=[[r['x'],r['s'],r['d'],wolf_m(old.cm_params(r['s'],r['d'],r['g_gl'],-1))]
                            for r in triple],min_scale_step=np.diff(mins).min(),
                   last_rel=max(abs(r['m']/r['limit']-1) for r in limits[4::5])),
        sample=dict(seed=SEED,symmetric_error=max(abs(pt(*sym)-1/(np.hypot(1,score)+score))),
                    **{k:sum(r[k] for r in batches) for k in ('count','violations43','violations46')},
                    **{k:min(r[k] for r in batches) for k in ('min_physical','min43','min46')},
                    **{k:max(r[k] for r in batches) for k in ('max_rel_wolf','max_gap')}))
    output.write_text(json.dumps(result,indent=2,default=lambda x:x.item(),allow_nan=False)+'\n')
    if plot:
        draw(out,cloud,fig)
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,help='Unpacked arXiv v2 EPS directory')
    parser.add_argument('--output',type=Path,default=BASE/'metrics.json')
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    run(args.output,args.source,args.plot)
