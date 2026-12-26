"""Opatrný, Kurizki and Welsch, quant-ph/9907048v1, Figs. 2–7."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import gammaln, roots_hermite

import cochrane_protocols as cv
import opatrny_photon_subtraction as old

BASE = old.BASE.parent/'odd-cat-transfer-20261226'
Q, R, ALPHA = .8178, .15, 1.5j
SRC = '6e486e5c8b0e4797640967de38ac9fe8ae8b11cbfe7571e921a6eafd1bddc8aa'


def surfaces(eps, wigner):
    """Follow both edges of each MATLAB triangle from its EPS stack.
    Recover grid indices using connectivity, without using the heights.
    """
    a, b, dx, dy = (30, 20, 2028, 738) if wigner else (24, 24, 1503, 1262)
    triangles = np.array([list(map(int, line.split()[:6])) for line in eps.splitlines()
                          if line.endswith(' 3 MP')]).reshape(-1, 2*a*b, 3, 2)
    panels = []
    for tri in triangles:
        graph = defaultdict(list)
        for seq in np.cumsum(tri[:, ::-1], axis=1):
            for u, v in zip(seq, seq[1:]):
                h = v[0]-u[0]
                step = np.array([1,0]) if abs(h-dx/a)<1 else np.array([0,1])
                assert np.abs(h - step[0]*dx/a + step[1]*dy/b) < 1.1
                graph[tuple(u)].append((tuple(v), step))
                graph[tuple(v)].append((tuple(u), -step))
        start = max(graph)
        todo = [start]
        ij = {start: np.array([a,0])}
        grid = np.zeros((a+1,b+1,2), int)
        while todo:
            u = todo.pop()
            grid[tuple(ij[u])] = u
            for v, step in graph[u]:
                new = ij[u]+step
                if v not in ij:
                    ij[v] = new
                    todo.append(v)
                else:
                    assert np.all(new == ij[v])
        assert len(ij) == len(graph) == (a+1)*(b+1) and np.all(grid[:,:,0])
        panels.append(grid.tolist())
    return panels


def paths(eps):
    parts = []
    for m in re.finditer(r'(\d+) MP stroke', eps):
        n = int(m[1])
        if n < 6 and n != 4:
            continue
        terms = eps[:m.start()].split()[-2*n:]
        xy = np.cumsum(np.array(terms, int).reshape(n,2)[::-1], axis=0).tolist()
        if parts and parts[-1][0] == xy[-1]:
            parts[-1] = xy[:-1] + parts[-1]
        else:
            parts.append(xy)
    return parts


def extract(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SRC:
        raise ValueError('unexpected arXiv source')
    with tarfile.open(source) as tf:
        def read(name):
            return tf.extractfile(name+'.eps').read().decode('latin1')
        data = {'2':paths(read('fentrnc')), '7':paths(read('fringes'))}
        for k, file in enumerate(['fwignera','fwigcona','ffidelsa','fprobabsa'], 3):
            data[str(k)] = surfaces(read(file), k<=4)
        return data

def resource(r, n, cutoff=256):
    """Equal counts and equal beam splitters. Conditional state by continuity at r=0."""
    r = np.atleast_1d(r)
    k = np.arange(cutoff)
    c = np.exp(gammaln(k+n+1)-gammaln(k+1)-gammaln(n+1)) * (Q*(1-r[:,None]**2))**k
    mass = (c*c).sum(axis=1)
    prob = mass*(1-Q**2)*(Q*r**2)**(2*n)
    return c/np.sqrt(mass[:,None]), prob


def conditional(beta, lam, sub, nmax=192):
    """Coefficients of D(-beta)|cat> from displaced coherent states.
    First and second moments of the diagonal filter give overlap and density.
    """
    beta = np.asarray(beta)[...,None]
    k = np.arange(nmax)
    def shifted(a):
        u = a-beta
        return np.exp(-.5*(abs(u)**2+gammaln(k+1))-1j*np.imag(beta*a.conjugate()))*u**k
    a = (shifted(ALPHA)-shifted(-ALPHA))/np.sqrt(2*(1-np.exp(-2*abs(ALPHA)**2)))
    c = lam**k * ((1+k) if sub else 1)
    c = c * np.sqrt((1-lam**2)**3/(1+lam**2) if sub else (1-lam**2))
    weight = abs(a)**2
    mass = weight @ (c*c)
    return (weight@c)**2/mass, mass/np.pi


def fourier(lam, sub, order=96):
    """Output characteristic function divided by the Hermite weight."""
    from dellanno_nongaussian_teleportation import chi_resource
    v, w = roots_hermite(order)
    z = np.sqrt(2)*(v[:,None] + 1j*v)
    u = z*ALPHA.conjugate()
    chi = (np.cos(2*u.imag)-np.exp(-2*abs(ALPHA)**2)*np.cosh(2*u.real))/(1-np.exp(-2*abs(ALPHA)**2))
    if lam is not None:
        kind = 'photon_subtracted' if sub else 'gaussian'
        chi *= chi_resource(kind, z, np.arctanh(lam))
    def kernel(x):
        return w*np.exp(-2j*np.outer(x,v))
    def wigner(x, p):
        return (kernel(x)@chi.T@kernel(p).conj().T).real/np.pi**2
    # Integrate over p, selecting Re(z) = 0 analytically.
    marginal = (1-np.exp(-2*abs(ALPHA)**2)*np.cosh(2*np.sqrt(2)*v*ALPHA.imag))/(1-np.exp(-2*abs(ALPHA)**2))
    if lam is not None:
        marginal *= chi_resource(kind, 1j*np.sqrt(2)*v, np.arctanh(lam))
    return wigner, lambda x: (kernel(x)@marginal).real/np.pi


def fixed_output(lam, sub, beta=.1+.2j, n=28):
    """Conditional wavefunction for Fig. 4 and both readings of Eq. (23)."""
    a = old.cat_amplitudes(ALPHA, n)
    d = old.displacement_matrix(beta, n)
    c = lam**np.arange(n+1)
    if sub:
        c *= np.arange(1,n+2)
    b = d@(c*(d.conj().T@a))
    b /= np.linalg.norm(b)
    return b, float(abs(np.vdot(a,b))**2), float(sum(abs(a.conj()*b)**2))


def parity_grid(b, x, p):
    """W(x,p)=<D(2z) parity>/pi, with z=(x+ip)/sqrt(2)."""
    def evaluate(z):
        d = old.displacement_matrix(2*z, len(b)-1)
        return np.vdot(b, d@(b*(-1)**np.arange(len(b)))).real/np.pi
    return np.array([[evaluate((a+1j*y)/np.sqrt(2)) for y in p] for a in x])


def mesh(k, grid):
    gx, gy = np.array(grid).transpose(2,0,1)
    a, b = np.array(gx.shape)-1
    i, j = np.indices(gx.shape)/np.array([a,b])[:,None,None]
    if k in '34':
        return np.linspace(-3,3,31), np.linspace(-4,4,21), (2339-131*i-361*j-gy)/6644, 6644
    scale = 3322 if k=='5' else 60400
    return np.linspace(-8,8,25), np.linspace(-9,9,25), (4665-376*i-449*j-gy)/scale, scale

def transfer(sub, data, record):
    lam = Q*(1-R**2) if sub else Q
    arm = 'sub' if sub else 'twb'
    a = int(sub)
    exact = cv.integrate(lam, 1, ALPHA, sub, ALPHA, -1, 96)
    cross = cv.characteristic(lam, ALPHA, -1, sub)
    x, p, y, scale = mesh('4', data['4'][a])
    state, f, literal = fixed_output(lam, sub)
    field = parity_grid(state, x, p)
    record('4_'+arm, x, p, y, field, scale)
    record('4_'+arm+'_conjugate', x, p, y, field[:,::-1], scale)
    at_origin = fixed_output(lam, sub, beta=0j)
    x, p, ref, sf = mesh('5', data['5'][a])
    _, _, density, sp = mesh('6', data['6'][a])
    # In the EPS labels the right axis is P1. In the alternative below
    # the right axis (step 2/3) is X0, the left (step 3/4) P1.
    printed = p[None,:]+1j*x[:,None]
    beta = x[:,None]+1j*p[None,:]
    levels = []
    for n in range(14, 72):
        fn, _ = conditional(beta, lam, sub, n)
        err = abs(fn-ref)*sf
        levels.append([arm, n, int((err<=3).sum()), float(np.sqrt(np.mean(err**2))), float(err.max())])
    for case, z, n in [('labels', printed, 192), ('swapped',beta,192), ('swapped36',beta,36)]:
        fv, pv = conditional(z, lam, sub, n)
        record('5_'+arm+'_'+case, x, p, ref, fv, sf)
        record('6_'+arm+'_'+case, x, p, density, pv, sp)
    high, high_p = conditional(beta, lam, sub)
    higher, higher_p = conditional(beta, lam, sub, 224)
    _, rho0 = conditional(.1+.2j, lam, sub)
    return dict(fidelity=round(exact, 14), characteristic=cross, fixed_F=f, fixed_P=rho0, fixed_literal=literal,
                center_F=at_origin[1], center_literal=at_origin[2],
                raw_grid_fidelity=float((high*high_p).sum()/2),
                raw_grid_mass=float(high_p.sum()/2), grid36_fidelity=float((fv*pv).sum()/2),
                grid36_mass=float(pv.sum()/2), eps_sum=float((ref*density).sum()/2),
                above_09=[int((v>.9).sum()) for v in [ref, high, fv]],
                radius_squared=[float((v*abs(beta)**2).sum()/v.sum()) for v in [density,high_p,pv]],
                convergence=max(abs(exact-cross), float(abs(high-higher).max()),
                                float(abs(high_p-higher_p).max()))), levels


def waveforms(i, data, record):
    lam = [None, Q, Q*(1-R**2)][i]
    arm = ['input','twb','sub'][i]
    W, margin = fourier(lam, i==2)
    # File order is panel b, a, c as fixed by the panel translations.
    x, p, ref, s = mesh('3', data['3'][[1,0,2][i]])
    record('3_'+arm, x, p, ref, W(x,p), s)
    path = np.array(data['7'][2-i])
    x = np.arange(-150,151)/50
    assert max(abs(path[:,0]-(691+5533*(x+3)/6))) <= .51
    y = (4665-path[:,1])*.8/4147
    grid = margin(x)
    window = W(x, np.arange(-40,41)/10).sum(axis=1)*.1
    record('7_'+arm, x, None, y, grid, 4147/.8)
    record('7_'+arm+'_window', x, None, y, window, 4147/.8)
    peak = minimize_scalar(lambda z:-margin(z)[0], bounds=(0,1), method='bounded')
    value = (-peak.fun-margin(0)[0])/(-peak.fun+margin(0)[0])
    _, check = fourier(lam, i==2, 128)
    lo, hi = y[150], max(y)
    return dict(eps_half_width_interval=[(hi-lo+sign*6*.8/4147)/(hi+lo) for sign in (-1,1)],
                center=grid[150], peak=-peak.fun, peak_x=peak.x, continuous=value,
                on_grid=old.fringe_visibility(x,grid), eps=old.fringe_visibility(x,y),
                window=old.fringe_visibility(x,window), window_center=window[150],
                convergence=float(abs(grid-check(x)).max()))


def entanglement(paths2, record):
    assert paths2[3][:190] == paths2[4]
    for i, path in enumerate(paths2):
        if i == 4:
            continue
        n = [0,1,2,3,3,4,1,2,3,4][i]
        px, py = np.array(path).T
        gain = i < 6
        scale = 4147/(5 if gain else .02)
        r = (px-691)/(5528 if gain else 5533/.4)
        y = (4665-py)/scale
        shown = (px<=6224)&(py>=518)
        def calc(radius):
            state, prob = resource(radius,n)
            return np.array([old.entropy_bits(c) for c in state]) if gain else prob
        name = '2_'+('entropy' if gain else 'probability')+str(n)
        record(name, r, None, y, calc(r), scale, shown)
        inferred = np.rint(r*191)/191
        if not gain:  # Last vertex was clipped outside the inset.
            inferred[-1] = r[-1]
        record(name+'_grid', inferred, None, y, calc(inferred), scale, shown)
    def entropy(r,n):
        return old.entropy_bits(resource(r,n)[0][0])
    return dict(baseline=entropy(0,0), limit=entropy(0,1)-entropy(0,0),
                gain_at_R=entropy(R,1)-entropy(0,0), success=resource(R,1)[1][0],
                zero_success=resource(0,1)[1][0], legacy_zero=old.resource_coeffs(Q,1,1,0,0,40)[-1])

def save(path, header, rows):
    with path.open('w', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


def run(output, source=None, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        data = extract(source)
        output.with_name('vertices.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        data = json.loads((BASE/'vertices.json').read_text())
    rows, levels, stats, curves = [], [], {}, {}
    def record(name, x, p, y, calc, scale, shown=None):
        if shown is None:
            shown = np.ones(y.shape, bool)
        err = abs(y-calc)*scale
        stats[name] = dict(visible=int(shown.sum()), passed=int(sum(err[shown]<=3)),
                           max_eps=float(err[shown].max()), outside=int((~shown).sum()))
        curves[name] = (x, p, y, calc)
        for loc in np.ndindex(y.shape):
            rows.append([name, x[loc[0]], '' if p is None else p[loc[1]], y[loc], calc[loc],
                         calc[loc]-y[loc], err[loc], shown[loc]])
    metrics = dict(entanglement=entanglement(data['2'],record))
    for i, name in enumerate(['input','twb','sub']):
        metrics[name] = {}
        if i:
            metrics[name], scan = transfer(i==2, data, record)
            levels.extend(scan)
        metrics[name]['fringes'] = waveforms(i,data,record)
    metrics['comparisons'] = stats
    save(output.with_name('curves.csv'), 'curve right left paper computed diff abs_eps visible', rows)
    save(output.with_name('cutoffs.csv'), 'arm levels passed rms_eps max_eps', levels)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    if plot:
        draw(curves, output.with_name('comparison.png'))
    return metrics

def draw(curves, dest):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(12, 7), layout='constrained')
    colors = ['#77747e','#1c5a82','#bd4217','#238776','#826199']
    ax = axes[0,0]
    for i in range(5):
        r, _, y, f = curves['2_entropy'+str(i)]
        ax.plot(r,f, color=colors[i], label=str(i))
        ax.scatter(r[::6],y[::6],color='k',s=3,alpha=.4)
    ax.set(title='2   Entanglement (bits)', xlabel='Amplitude reflectance')
    ax.legend(ncol=3,frameon=False,fontsize=8)
    for i, arm in enumerate(['input','twb','sub']):
        name = ['Input','Squeezed','Subtracted'][i]
        for col, key in [(1,'3_'+arm),(2,'4_'+arm+'_conjugate')]:
            if key not in curves:
                continue
            x, p, y, f = curves[key]
            I = len(x)//2
            axes[0,col].plot(p,f[I],color=colors[i], label=name)
            axes[0,col].scatter(p,y[I],color='k',s=7,alpha=.45)
        x, _, y, f = curves['7_'+arm]
        axes[1,2].plot(x,f,color=colors[i],label=name)
        axes[1,2].scatter(x[::5],y[::5],s=5,color='k',alpha=.45)
        if i:
            for col, k in enumerate(['5','6']):
                x,p,y,f = curves[k+'_'+arm+'_swapped36']
                axes[1,col].plot(x,f[:,12],color=colors[i], label=name)
                axes[1,col].scatter(x,y[:,12],color='k',s=8,alpha=.5)
                if k=='5':
                    axes[1,col].plot(x,curves[k+'_'+arm+'_swapped'][3][:,12],
                                     color=colors[i],lw=1,ls=':')
    for ax,label,xlabel in zip(list(axes.flat)[1:],
         ['3   Average W(0,p)','4   Conditional W(0,p)','5   Fidelity at P = 0',
          '6   Density at P = 0','7   Position fringes'],['p','p','X','X','x']):
        ax.set(title=label, xlabel=xlabel)
        ax.legend(frameon=False,fontsize=8)
    for ax in axes.flat:
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.15)
    fig.suptitle('Odd-cat teleportation   •   EPS points in black   •   dotted in Fig. 5: converged filter')
    fig.savefig(dest, dpi=140)
    plt.close(fig)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path)
    ap.add_argument('--output', type=Path, default=BASE/'metrics.json')
    ap.add_argument('--plot', action='store_true')
    args = ap.parse_args()
    run(args.output, args.source, args.plot)
