"""Wolf et al., quant-ph/0306177v2. Vacuum covariance I, optical squeezing r."""
import argparse
import csv
import json
from pathlib import Path
import re

import numpy as np
from numpy.polynomial import Polynomial
from scipy.linalg import block_diag
from scipy.optimize import brentq

import wolf_gaussian_eof as old
import fiurasek_optimum as fg

BASE = old.ROOT/"results/wolf-fiber-20261226"
SEED = 20261226
TOL = 1e-9


def extract(source):
    figures = {}
    for fig, file in ((2, "fibergeof3b"), (3, "fibergeof2b")):
        data = (source/(file+".eps")).read_text("latin1").split("clip\nnewpath\n.001 w\n")[1]
        for mode, chunk in zip(("asymmetric", "symmetric"), data.split("Mabsdash\n")):
            points = re.findall(r"^([.\d]+) ([.\d]+) [mL]$", chunk, re.M)
            assert len(points) == 31
            figures[str(fig)+mode] = [[float(x), float(y)] for x, y in points]
    data = (source/"3dgray.eps").read_text("latin1")
    faces = re.findall(r"^([.\d ]+) Metetra$", data, re.M)
    assert len(faces) == 27**2
    vertices = {}
    for idx, quad in enumerate(faces):
        j, i = divmod(idx, 27)
        for key, p in zip(((i,j), (i,j+1), (i+1,j+1), (i+1,j)),
                          np.array(quad.split(), float).reshape(4, 2).tolist()):
            assert vertices.setdefault(key, p) == p
    assert len(vertices) == 28**2
    figures["4"] = [[*ij, *p] for ij, p in sorted(vertices.items())]
    return figures


def project(camera, xyz):
    xyw = camera@np.r_[xyz, 1]
    return xyw[:2]/xyw[2]


def depth(camera, u, v, xy):
    base = camera@np.array([u, v, 0, 1])
    a = camera[:2, 2]-camera[2, 2]*np.asarray(xy)
    return a@(base[2]*np.asarray(xy)-base[:2])/(a@a)


def calibrate():
    # Mathematica perspective. Only EPS box edges and ticks, no data vertices.
    corners = [[.54345,.51945],[.02676,.33987],[.97037,.26887],[.40635,0],
               [.54630,.73414],[0,.57749],[1,.51492],[.40044,.27455]]
    a, b = [], []
    for k, (x, y) in enumerate(corners):
        u, v, z = k%2, k//2%2, k//4
        a.extend([[u,v,z,1,0,0,0,0,-x*u,-x*v,-x*z], [0,0,0,0,u,v,z,1,-y*u,-y*v,-y*z]])
        b.extend([x,y])
    camera = np.r_[np.linalg.lstsq(a, b, rcond=None)[0], 1].reshape(3, 4)
    z_ticks = [[.97103,.2744],[.98084,.35583],[.99105,.44063]]
    slope, offset = np.polyfit([0, 5, 10], [depth(camera, 0, 1, p) for p in z_ticks], 1)
    ticks = [([x/5,1,0], p) for x, p in enumerate([[.97037,.26887],[.87194,.22195],[.76703,.17194],
                                                    [.65499,.11853],[.53505,.06135],[.40635,0]])]
    ticks.extend([([1,x/3,0], p) for x, p in enumerate([[.02676,.33987],[.13569,.24234],[.2609,.13023]])])
    ticks.extend([([0,1,offset+x*slope], p) for x, p in [(0,z_ticks[0]),(5,z_ticks[1]),(10,z_ticks[2]),
                                                           (1,[.97296,.29043]),(14,[.99953,.51104])]])
    residual = max(fg.err(project(camera, xyz)-p) for xyz, p in ticks)
    return camera, slope, offset, residual


def surface(vertices):
    camera, slope, offset, residual = calibrate()
    rows = []
    for i, j, x, y in vertices:
        u, v = i/27, j/27
        r, ell = 5*u, .3*v
        e = old.fiber_eg(r, ell, 0.)
        ref = (depth(camera, u, v, (x,y))-offset)/slope
        dx, dy = project(camera, [u,v,offset+slope*e])-[x,y]
        rows.append(dict(i=i, j=j, r=r, ell=ell, EPS_E=ref, E=e, diff=e-ref, dx=dx, dy=dy,
                         passed=bool(max(abs(dx),abs(dy)) <= .5/405.5625)))
    return rows, residual


def rim(a, b, q, p, clean_rank=True):
    """Optimize Eqs. (26)-(30) on the whole rim, including rank zero and one."""
    upper = np.array([[a, q], [q, b]])
    lower = np.linalg.inv([[a, p], [p, b]])
    w, v = np.linalg.eigh(upper-lower)
    # A one-sided pure-loss channel leaves a vacuum normal mode. Tiny
    # spurious eigenvalues become order sqrt(eps) in the rim parameter.
    tol = 32*np.finfo(float).eps*max(np.linalg.norm(upper), np.linalg.norm(lower))
    if w[0] < -tol:
        raise ValueError("Unphysical covariance")
    if clean_rank:
        w[w<tol] = 0.
    l = v@np.diag(np.sqrt(np.maximum(w, 0)))
    # X = lower + L u u^T L^T. With u=(1,z)/sqrt(1+z^2), m-1=f^2/d.
    h = Polynomial([1., 0., 1.])
    x, y = (Polynomial(row) for row in l)
    f = lower[0,1]*h+x*y
    d = h*(np.linalg.det(lower)*h+lower[1,1]*x*x-2*lower[0,1]*x*y+lower[0,0]*y*y)
    stat = 2*f.deriv()*d-f*d.deriv()
    # Highest power cancels exactly. Also include z=infinity and the constant case.
    roots = list(f.roots())+list(Polynomial(stat.coef[:5]).roots())
    candidates = [(0.,1.), (1.,0.)]+[(1.,z.real) for z in roots if abs(z.imag)<1e-6]
    def candidate(u):
        t = l@u
        return lower+np.outer(t,t)/np.dot(u,u)
    def score(xx):
        return abs(xx[0,1])/np.sqrt(np.linalg.det(xx))
    opt = min(map(candidate, candidates), key=score)
    cm = block_diag(opt, np.linalg.inv(opt))[[0,2,1,3]][:, [0,2,1,3]]
    return old.H(.5*np.arcsinh(score(opt))), cm, max(abs(np.linalg.det(upper-opt)), abs(np.linalg.det(opt-lower)))


def fiber(ell, tau, mode, factor=1.):
    t = 1+2/np.expm1(1/tau) if tau else 1.
    x = np.exp(-ell)
    c, k = factor*np.cosh(2.), factor*np.sinh(2.)*x
    if mode == "symmetric":
        a = b = t+(c-t)*x
    else:
        a, b = t+(c-t)*x*x, c
    return a, b, k, -k


def closed(a, b, q, p):
    """Equal and opposite correlations. Largest feasible v=exp(-2r) up to one."""
    assert q == -p
    d = a*b-q*q
    disc = (d-1)**2-(a-b)**2
    if abs(disc)<1e-12:
        disc = 0.
    v = (d+1+np.sqrt(disc))/(a+b+2*q)
    return old.H(-.5*np.log(min(1., v)))


def lines(vertices):
    rows = []
    for fig, scale in ((2,.247214),(3,.247213)):
        for mode in ("asymmetric","symmetric"):
            for i, (x,y) in enumerate(vertices[str(fig)+mode]):
                ell = i/60
                a = fiber(ell, fig-2, mode)
                val, _, residual = rim(*a)
                ref = y/scale
                diagnostic = closed(*fiber(ell, fig-2, mode, 1.001))
                dx, dy = 2*ell-x, val*scale-y
                dd = diagnostic*scale-y
                rows.append(dict(fig=fig, mode=mode, ell=ell, EPS_E=ref, E=val, diff=val-ref, dx=dx, dy=dy,
                                 passed=bool(max(abs(dx),abs(dy))<=.001), thermal_input=diagnostic,
                                 diagnostic_diff=diagnostic-ref, diagnostic_dy=dd, diagnostic_pass=bool(abs(dd)<=.001),
                                 uncleaned_err=abs(rim(*a, clean_rank=False)[0]-closed(*a)), closed_err=abs(val-closed(*a)), old_err=abs(val-old.fiber_eg(1,ell,fig-2,mode)),
                                 rim_err=residual))
    return rows


def standard(cm):
    """Interleaved quadratures. Return Eq. (15) parameters and local congruence."""
    def whiten(v):
        return np.linalg.det(v)**.25*np.linalg.inv(fg.sqrt_pos(v))
    w = block_diag(whiten(cm[:2,:2]), whiten(cm[2:,2:]))
    u, _, vt = np.linalg.svd((w@cm@w.T)[:2,2:])
    rot = block_diag(np.diag([1.,np.linalg.det(u)])@u.T, np.diag([1.,np.linalg.det(vt)])@vt)@w
    g = rot@cm@rot.T
    return (g[0,0],g[2,2],g[0,2],g[1,3]), rot


def general(rng, i):
    s = fg.sympl(2,rng)
    cm = s@np.diag(np.repeat(rng.uniform(1.01,1.8,2),2))@s.T
    coeff, rot = standard(cm)
    energy, target, residual = rim(*coeff)
    inv = np.linalg.inv(rot)
    pure = inv@target@inv.T
    # Sec. IV: output mixed >= same map on pure >= pure operation on pure.
    u, v = fg.sympl(2,rng), fg.sympl(2,rng)
    op = fg.joint(u@u.T, v@v.T)
    noise = rng.normal(size=(8,3))*.06
    noisy = op+noise@noise.T
    out = fg.bell(noisy, cm)[0]
    middle = fg.bell(noisy, pure)[0]
    trial = fg.bell(op, pure)[0]
    eo, _, _ = rim(*standard(out)[0])
    ep = old.H(.5*np.arccosh(max(1.,np.sqrt(np.linalg.det(trial[:2,:2])))))
    return dict(i=i, a=coeff[0], b=coeff[1], q=coeff[2], p=coeff[3], E=energy, E_out=eo, E_trial=ep,
                old_err=abs(energy-old.eg_general(*coeff)[0]), rim_err=residual,
                feasible=fg.least(cm-pure), order_input=fg.least(out-middle), order_noise=fg.least(middle-trial),
                purity=max(fg.err(g@fg.omega(2)@g-fg.omega(2)) for g in (pure,trial)))


def mixed(rng, i):
    states, witnesses, values, analytic = [], [], [], []
    for j in range(2+i%4):
        # Covariance with c_q>=|c_p|. Add independent position/momentum noise.
        r = rng.uniform(.12,1.35)
        c, s = np.cosh(2*r), np.sinh(2*r)
        n = c+rng.uniform(.02,.6)
        q, p = s, -s+rng.uniform(0,min(n-c, s))
        cm = np.block([[n*np.eye(2),np.diag([q,p])],[np.diag([q,p]),n*np.eye(2)]])
        e, pure, _ = rim(n,n,q,p)
        states.append(cm)
        witnesses.append(pure)
        values.append(e)
        analytic.append(old.eg_symmetric(n,q,p))
    g, pure = block_diag(*states), block_diag(*witnesses)
    # Lower bound from all ordered small PT eigenvalues of the mixed product.
    signs = np.tile([1,1,1,-1],len(states))
    spectrum = old.symplectic_eigenvalues(g*np.outer(signs,signs))[:len(states)]
    lower = sum(old.H(max(0., -.5*np.log(x))) for x in spectrum)
    keep = np.flatnonzero(np.arange(len(g))%4<2)
    local = old.symplectic_eigenvalues(pure[np.ix_(keep,keep)])
    upper = sum(((a+1)*np.log2(a+1)-a*np.log2(a)) for a in (local-1)/2 if a>1e-14)
    return dict(i=i, copies=len(states), entangled=sum(int(x>TOL) for x in values), lower=lower, upper=upper,
                summed=sum(values), gap=upper-lower, add_diff=upper-sum(values),
                sym_err=max(abs(x-y) for x,y in zip(values,analytic)), feasible=fg.least(g-pure),
                physical_min=min(old.symplectic_eigenvalues(g)), purity=abs(np.linalg.det(pure)-1))


def fiber_checks(line):
    stats = {}
    for name in ("2asymmetric","2symmetric","3asymmetric","3symmetric"):
        sub = [d for d in line if str(d["fig"])+d["mode"] == name]
        stats[name] = dict(passed=sum(x["passed"] for x in sub), diagnostic=sum(x["diagnostic_pass"] for x in sub),
                           max_dy=max(abs(x["dy"]) for x in sub), max_diff=max(abs(x["diff"]) for x in sub),
                           diagnostic_dy=max(abs(x["diagnostic_dy"]) for x in sub))
    def gap(x):
        return closed(*fiber(x,1,"asymmetric"))-closed(*fiber(x,1,"symmetric"))
    cross = brentq(gap, .03, .1, xtol=1e-14)
    t = 1+2/np.expm1(1)
    approx = brentq(lambda x: closed(*fiber(x,1,"asymmetric",1.001))-
                    closed(*fiber(x,1,"symmetric",1.001)), .03,.1)
    sat = []
    for ell in (.2,.5,1.):
        e4, e8 = (old.fiber_eg(r,ell,0.) for r in (4.,8.))
        sat.append(dict(ell=ell, E4=e4, E8=e8, relative=(e8-e4)/e8,
                        limit=old.H(-.5*np.log1p(-np.exp(-ell)))))
    return dict(curves=stats, crossing=cross, E_cross=closed(*fiber(cross,1,"symmetric")),
                diagnostic_cross=approx, before=gap(.05), after=gap(4/60),
                end_asym=.5, end_sym=np.log((t-np.exp(-2))/(t-1)), saturation=sat)


def run(output, source=None, draw=False):
    base = output.parent
    base.mkdir(parents=True, exist_ok=True)
    vertices = extract(source) if source else json.loads((BASE/"vertices.json").read_text())
    (base/"vertices.json").write_text(json.dumps(vertices,separators=(",",":"))+"\n")
    line = lines(vertices)
    grid, calibration = surface(vertices["4"])
    rng = np.random.default_rng(SEED)
    single = [general(rng,i) for i in range(64)]
    products = [mixed(rng,i) for i in range(32)]
    for name, rows in (("lines",line),("surface",grid),("operations",single),("products",products)):
        with (base/(name+".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    def largest(rows, *fields):
        return max(abs(x[k]) for x in rows for k in fields)
    spectral = dict(old_err=largest(single+line,"old_err"), rim_err=largest(single+line,"rim_err"),
                    closed_err=largest(line,"closed_err"), symmetric_err=largest(products,"sym_err"),
                    pure_err=largest(single+products,"purity"), gap=largest(products,"gap"),
                    additivity=largest(products,"add_diff"),
                    monotonicity=max(max(x["E_out"]-x["E_trial"], x["E_trial"]-x["E"]) for x in single))
    worst = min([x["feasible"] for x in single+products]+[min(x["order_input"],x["order_noise"]) for x in single])
    summary = fiber_checks(line)
    correct = True
    for fig in (2,3):
        a, s = [[x for x in line if x["fig"]==fig and x["mode"]==m] for m in ("asymmetric","symmetric")]
        for u, v in zip(a[1:],s[1:]):
            sign = 1 if fig==2 or u["ell"]<summary["crossing"] else -1
            correct &= min(sign*(u[k]-v[k]) for k in ("E","EPS_E")) > 0
    passed = (max(spectral.values()) < TOL and worst >= -TOL and correct and all(x["passed"] for x in grid)
              and all(0 < d["relative"] < .02 for d in summary["saturation"]))
    vals = dict(paper_reproduced=bool(passed), seed=SEED, tolerance=TOL, raw_lines=sum(x["passed"] for x in line),
                ordering=bool(correct), fiber=summary, highest_errors=spectral, min_margin=worst,
                uncleaned_max=largest(line,"uncleaned_err"), uncleaned_failed=sum(int(x["uncleaned_err"]>TOL) for x in line),
                mixed_copies=sum(x["copies"] for x in products), entangled=sum(x["entangled"] for x in products),
                nonzero_input=sum(int(x["E"]>TOL) for x in single), nonzero_output=sum(int(x["E_out"]>TOL) for x in single),
                min_normal_mode=min(x["physical_min"] for x in products),
                optical_H1=old.H(1), literal_H2=old.H(2), calibration=calibration,
                surface=dict(passed=sum(x["passed"] for x in grid), max_dx=largest(grid,"dx"),
                             max_dy=largest(grid,"dy"), max_diff=largest(grid,"diff")),
                note="Pure input for all conclusions. 1.001 times the input CM is a post hoc diagnostic only.")
    output.write_text(json.dumps(vals, indent=2, allow_nan=False)+"\n")
    if draw:
        plot(base,line,grid,products)
    return vals


def plot(base,line,grid,products):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2,2,figsize=(10,7.2),layout="constrained")
    for f, ax in zip((2,3),axes[0]):
        for mode, color in (("asymmetric","#216298"),("symmetric","#bc471d")):
            sub = [x for x in line if x["fig"] == f and x["mode"] == mode]
            ell = [x["ell"] for x in sub]
            ax.plot(ell,[x["E"] for x in sub],color=color,label=mode.title())
            ax.scatter(ell,[x["EPS_E"] for x in sub],s=17,facecolors="none",edgecolors=color,lw=.8)
        ax.set(xlabel="Length / absorption length",ylabel="Gaussian EoF (ebits)",
               title=f"Fig. {f}    τ = {f-2}    ·    circles: EPS")
        ax.legend(fontsize=8)
    ax = axes[1,0]
    for j, color in zip((0,1,9,18,27),("#33354d","#3563a0","#298884","#c18a1e","#b64321")):
        sub = [x for x in grid if x["j"]==j]
        r = [x["r"] for x in sub]
        ax.plot(r,[x["E"] for x in sub],color=color,label=f'{sub[0]["ell"]:.3f}')
        ax.scatter(r,[x["EPS_E"] for x in sub],s=12,lw=.6,facecolors="none",edgecolors=color)
    ax.set(xlabel="Input squeezing r", ylabel="Gaussian EoF (ebits)",title="Fig. 4    Five of 28 lengths")
    ax.legend(fontsize=8,title="Length",ncol=2)
    ax = axes[1,1]
    x = [d["lower"] for d in products]
    y = [d["upper"] for d in products]
    ax.plot([0,5],[0,5],ls=":",color="0.55")
    m = ax.scatter(x,y,c=[d["copies"] for d in products],cmap="viridis",s=28)
    fig.colorbar(m,ax=ax,label="Pairs",ticks=[2,3,4,5])
    ax.set(title="Prop. 3    Mixed products",xlabel="Joint lower bound (ebits)",ylabel="Feasible entropy (ebits)")
    fig.savefig(base/"comparison.png",dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=BASE/"metrics.json")
    parser.add_argument("--source",type=Path,help="v2 EPS directory")
    parser.add_argument("--plot",action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.output,args.source,args.plot),indent=2))
