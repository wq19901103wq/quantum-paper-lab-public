"""Recompute lossless NEMS entanglement curves on the MATLAB source grids."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.constants import h, hbar, k as boltzmann
from scipy.optimize import minimize_scalar
from scipy.special import airy

from eisert_nems_entanglement import chain_K, _mode_step, matlab_paths, EPS_SHA256, ROOT

BASE = ROOT / 'results/eisert-switch-20261226'
HASHES = dict(EPS_SHA256, **{'Adiabatic2.eps': 'd17539623f19e6c3dd15c64ccfc6ed15bd8058a518b19379aa0ca292052d3a46'})
# Source y ticks from zero to 0.1 span 1363, 1690 and 3521 integer units.
SCALE = dict(lossless=4225 / .31, noisy=4225 / .25, ramp=4225 / .12)


def extract(source):
    """Read the upper edge in color order. Preserve clipped vertices separately."""
    result = {}
    for name, digest in HASHES.items():
        raw = (source / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Unexpected source {name}')
        kind = 'noisy' if 'Noisy' in name else 'ramp' if 'Adiabatic' in name else 'lossless'
        paths = matlab_paths(raw)
        colors = sorted((k for k in paths if k and any(k)), reverse=True)
        n = 101 if kind == 'ramp' else 500
        if len(colors) != (1 if kind == 'ramp' else 3):
            raise ValueError('unexpected color count')
        entries = []
        for color in colors:
            polygon = np.asarray(max(paths[color], key=len), dtype=int)
            x, y = polygon[1:n + 1].T
            if not np.all(np.diff(x) > 0) or np.any(polygon[n+1:, 1] != 4614):
                raise ValueError('not an area plot with a zero baseline')
            t0 = 0. if kind == 'lossless' else .1
            end = 40 if name == 'Circulant.eps' else 10 if kind == 'ramp' else 50
            expected = 900 + 5363 * (np.arange(1, n+1) / 10 - t0) / (end - t0)
            err = np.max(abs(x - expected))
            if err > 1.000001:
                raise ValueError(f'{name}: horizontal scale mismatch {err}')
            entries.append(dict(rgb=color, max_x_error=err, visible=int(sum(x <= 6263)),
                                heights=(4614 - y).tolist()))
        result[name] = entries
    return result


def ramp(omega, duration):
    """Exact linear-ramp solution of q'' + (1 + alpha*t) q = 0, alpha >= 0."""
    initial = np.tile(np.eye(2), (len(omega), 1, 1))
    if duration == 0:
        return initial
    active = abs(omega - 1) > 1e-13
    rate = np.cbrt((omega[active]**2 - 1) / duration)

    def fundamental(frequency):
        a, ap, b, bp = airy(-(frequency / rate)**2)
        return np.stack([a, b, -rate*ap, -rate*bp], axis=-1).reshape(-1, 2, 2)

    initial[active] = fundamental(omega[active]) @ np.linalg.inv(fundamental(1.))
    initial[~active] = _mode_step(omega[~active], duration)
    return initial


def staircase(omega, count, dt=.1, denominator=None):
    """Diagnostic: update coupling every 0.1 with count endpoint-inclusive levels."""
    state = np.tile(np.eye(2), (len(omega), 1, 1))
    if count > 1:
        for fraction in np.arange(1, count-1)/(denominator or (count-1)):
            state = _mode_step(np.sqrt(1 + fraction * (omega**2 - 1)), dt) @ state
    return state


class Pair:
    """Two exchange-symmetric sites. Return log2 negativity in the vacuum-I convention."""
    def __init__(self, K, second):
        eig, u = np.linalg.eigh(K)
        self.w = np.sqrt(eig)
        self.weights = .5 * np.stack([(u[0] + sign*u[second])**2 for sign in (1, -1)])

    def curve(self, time, state=None, signed=False):
        phase = np.atleast_1d(time)[:, None] * self.w
        cos, sin = np.cos(phase), np.sin(phase)
        a, b, c, d = cos, sin/self.w, -sin*self.w, cos
        if state is not None:
            a, b = a*state[:, 0, 0] + b*state[:, 1, 0], a*state[:, 0, 1] + b*state[:, 1, 1]
            c, d = c*state[:, 0, 0] + d*state[:, 1, 0], c*state[:, 0, 1] + d*state[:, 1, 1]
        # Symmetric/antisymmetric 2x2 blocks. Partial transpose swaps their momenta.
        q, p, h = [m @ self.weights.T for m in (a*a+b*b, c*c+d*d, a*c+b*d)]
        delta = q[:, 0]*p[:, 1] + q[:, 1]*p[:, 0] - 2*h[:, 0]*h[:, 1]
        # Expand the discriminant as differences to avoid inventing tiny early peaks.
        def cross(x, y):
            return x[:, 0]*y[:, 1] - x[:, 1]*y[:, 0]
        discriminant = cross(q, p)**2 + 4*cross(q, h)*cross(p, h)
        nu2 = (delta - np.sqrt(np.maximum(0., discriminant))) / 2
        raw = -.5 * np.log2(nu2)
        return raw if signed else np.maximum(0., raw)


def compare_quench(source):
    rows, summary = [], []
    t = np.arange(1, 501)/10
    for name, site in [('Circulant', 4), ('Open', 7)]:
        for c, data in zip([.3, .2, .1], source[name + '.eps'], strict=True):
            k = chain_K(8, c, periodic=site == 4)
            values = Pair(k, site).curve(t)
            count = data['visible']
            ref = np.asarray(data['heights']) / SCALE['lossless']
            diff = values - ref
            alt = values * np.log(2)
            visible = slice(0, count)
            metrics = dict(geometry=name, c=c, visible=count,
                           matches=int(sum(abs(diff[visible])*SCALE['lossless'] <= 1)),
                           clipped_matches=int(sum(abs(diff[count:])*SCALE['lossless'] <= 1)),
                           max_error=float(max(abs(diff[visible]))), max_error_all=float(max(abs(diff))),
                           target_peak=max(ref[visible]), peak=max(values[visible]),
                           peak_time=t[np.argmax(values[visible])],
                           peak_difference=max(values[visible])-max(ref[visible]),
                           ln_matches=int(sum(abs(alt[visible]-ref[visible])*SCALE['lossless'] <= 1)))
            if site == 7:
                k[0, 0] -= c
                k[-1, -1] -= c
                free = Pair(k, site).curve(t)
                metrics.update(free_peak=max(free), free_peak_time=t[np.argmax(free)])
            summary.append(metrics)
            rows.extend([name, c, x, int(i<count), y, z, z-y, ln]
                        for i, (x,y,z,ln) in enumerate(zip(t,ref,values,alt)))
    return rows, summary


def peaks(pair, state):
    grid = np.arange(4001) / 40
    y = pair.curve(grid, state)
    peaks = np.where((y[1:-1] > 1e-10) & (y[1:-1] >= y[:-2]) & (y[1:-1] > y[2:]))[0] + 1

    def refine(i):
        if i == 0 or i == len(y)-1:
            return grid[i], y[i]
        opt = minimize_scalar(lambda t: -pair.curve(t, state)[0],
                              bounds=(grid[i-1], grid[i+1]), method='bounded',
                              options={'xatol': 1e-10})
        return opt.x, -opt.fun

    first_t, first = refine(peaks[0]) if len(peaks) else (None, 0.)
    largest_t, largest = refine(np.argmax(y))
    return first_t, first, largest_t, largest, max(y[::4])


def switches(source):
    pair = Pair(chain_K(8, .1, periodic=False), 7)
    target = np.asarray(source['Adiabatic2.eps'][0]['heights'][:100]) / SCALE['ramp']
    smooth = [peaks(pair, ramp(pair.w, i/10)) for i in range(101)]
    discrete = [peaks(pair, staircase(pair.w, i)) for i in range(1, 101)]
    rows, summary = [], []
    for method, series in [('printed', smooth[1:]), ('shifted', smooth[:-1]), ('steps', discrete)]:
        for i, (ref, (t1, first, tm, high, grid)) in enumerate(zip(target, series), 1):
            rows.append([method, i/10, ref, t1, first, first-ref, tm, high, high-ref, grid, grid-ref])
        for j, rule in [(1,'first'), (3,'maximum'), (4,'sampled')]:
            v = np.array([p[j] for p in series])
            error = np.abs(v-target)
            summary.append(dict(method=method, selection=rule, matches=int(sum(error*SCALE['ramp'] <= 1)),
                                mean_error=error.mean(), max_error=max(error), worst=(np.argmax(error)+1)/10,
                                short_min=min(v[:9]), short_max=max(v[:9]), long_max=max(v[49:])))
    return rows, summary


def long_pair(n, geometry, size=4096):
    """Fourier/cosine or sine quadrature for the 1,n reduced state."""
    pair = Pair.__new__(Pair)
    if geometry == 'Open':
        k = np.arange(1, n+1) * np.pi/(n+1)
        a, b = np.sin(k), np.sin(n*k)
        pair.weights = np.stack([(a+b)**2, (a-b)**2])/(n+1)
    else:
        m = 2*(n-1) if geometry == 'Circulant' else size
        k = np.arange(m//2+1) * (2*np.pi/m)
        # Fold the two directions; 0 and pi occur only once.
        corr = np.cos(k*(n-1))
        pair.weights = np.stack([1+corr, 1-corr])*2/m
        pair.weights[:, [0,-1]] *= .5
    pair.w = np.sqrt(1 + .2*(1-np.cos(k)))
    return pair


def front(pair, t0):
    times = np.arange(-1000, 1001)/5 + t0
    values = np.concatenate([pair.curve(batch) for batch in np.array_split(times, 32)])
    i = np.argmax(values)
    if values[i] <= 1e-8 or i in (0, len(times)-1):
        return None if values[i] <= 1e-8 else times[i], values[i]
    opt = minimize_scalar(lambda t: -pair.curve(t)[0], bounds=(times[i-1],times[i+1]),
                          method='bounded', options={'xatol': 1e-9})
    return opt.x, -opt.fun


def distances():
    rows = []
    for n in [100,250,499,500,501,502,550,600,800,1000]:
        t0 = n*np.sqrt(1.2)/.2
        for geometry in ('Open', 'Circulant', 'Infinite'):
            t, value = front(long_pair(n, geometry), t0)
            error = None
            if geometry == 'Infinite':
                _, refined = front(long_pair(n, geometry, 8192), t0)
                error = abs(value-refined)
            rows.append([geometry, n, t0, t, value, error])
    return rows


def edge():
    rows = []
    for n in range(499, 511):
        t0 = n*np.sqrt(1.2)/.2
        pair = long_pair(n, 'Infinite')
        times = t0 + np.arange(-20000, 20001)/100
        values = np.concatenate([pair.curve(t, signed=True) for t in np.array_split(times, 500)])
        t = times[np.argmax(values)]
        optimum = minimize_scalar(lambda x: -pair.curve(x, signed=True)[0], bounds=(t-.01,t+.01),
                                  method='bounded', options={'xatol': 1e-10})
        rows.append([n, optimum.x, -optimum.fun, max(0., -optimum.fun)])
    return rows


def independent_check(n=501, time='2764.32', size=4096):
    """Full two-site PT spectrum without exchange-block reduction."""
    import mpmath as mp

    with mp.workdps(40):
        local, remote = mp.zeros(2), mp.zeros(2)
        for j in range(size//2 + 1):
            k = 2*mp.pi*j/size
            w = mp.sqrt(mp.mpf('1.2') - mp.cos(k)/5)
            c, s = mp.cos(w*mp.mpf(time)), mp.sin(w*mp.mpf(time))
            mode = mp.matrix([[c, s/w], [-w*s, c]])
            g = (mode * mode.T) * ((1 if j in (0, size//2) else 2)/mp.mpf(size))
            local += g
            remote += g*mp.cos((n-1)*k)
        v = mp.matrix(4)
        for i in range(4):
            for j in range(4):
                v[i,j] = (local if i//2 == j//2 else remote)[i%2, j%2]
        pt = mp.matrix([[0,1,0,0],[-1,0,0,0],[0,0,0,-1],[0,0,1,0]])
        nu = min(map(abs, mp.eig(pt*v, left=False, right=False)))
        return dict(n=n, t=time, nodes=size, nu=mp.nstr(nu, 24), log2=mp.nstr(-mp.log(nu, 2), 24))


def calibration(rows):
    # Intersect intervals from y ticks and the visible heights, preserving both nominal failures.
    visible = [row for row in rows if row[3]]
    y = np.array([row[5] for row in visible])
    height = np.rint([row[4]*SCALE['lossless'] for row in visible])
    nonzero = y > 1e-10
    ticks = np.array([.1, .2, .3])
    scale = np.r_[ticks, y[nonzero]]
    counts = np.r_[[1363, 2726, 4089], height[nonzero]]
    lo, hi = max((counts-1)/scale), min((counts+1)/scale)
    test = (lo+hi)/2
    return dict(tick_scale=13630, box_scale=SCALE['lossless'], joint_range=[lo,hi],
                total=len(y), tick_matches=int(sum(abs(13630*y-height) <= 1)),
                residuals_at_midpoint_max=max(abs(test*y-height)),
                box_misses=[[row[0],row[1],row[2],e] for row,e in zip(visible,y*SCALE['lossless']-height)
                            if abs(e)>1])


def discrete_checks(source):
    pair = Pair(chain_K(8, .1, periodic=False), 7)
    target = np.array(source['Adiabatic2.eps'][0]['heights'][:100])
    rows = []
    for dt in [.1,.05,.02,.01]:
        for method in ['round', 'floor', 'floor_fixed_slope']:
            series = []
            for i in range(100):
                exact = (i/10)/dt
                n = round(exact) if method == 'round' else int(exact)
                state = staircase(pair.w, n+1, dt, exact if method == 'floor_fixed_slope' else n)
                series.append(peaks(pair, state)[3:])
            for j, rule in enumerate(['maximum','sampled']):
                err = np.abs(np.asarray(series)[:,j]*SCALE['ramp']-target)
                rows.append([dt, method, rule, int(sum(err<=1)), np.mean(err), max(err)])
    return rows


def noisy_peaks(source):
    """Local thermal Markov diagnostic, not the finite-bath model."""
    from eisert_nems_entanglement import damped_quench_en

    row = []
    for name, site in [('Circulant', 4), ('Open', 7)]:
        for c, data in zip([.3, .2, .1], source[name+'Noisy.eps'], strict=True):
            t, e = damped_quench_en(chain_K(8,c,periodic=site==4), (0,site), 8)
            ref = np.array(data['heights']) / SCALE['noisy']
            for label, quantum in [('vacuum', np.inf), ('frequency', h), ('angular', hbar)]:
                beta = quantum * 5e9 / (.01 * boltzmann)
                # Same thermal factor on initial covariance and diffusion scales the full
                # Lyapunov solution, and hence the smallest PT symplectic eigenvalue.
                shift = -np.log2(np.tanh(beta/2))
                predicted = np.maximum(0., e[5::5]/np.log(2) - shift)
                row.append([name, c, label, beta if np.isfinite(beta) else None, shift,
                            max(ref), max(predicted), max(predicted)-max(ref),
                            np.mean(abs(predicted-ref))])
    return row


def plot(out):
    """The printed peak rule and the resolution-sensitive distance check."""
    from matplotlib import pyplot as plt

    def data(name):
        return np.genfromtxt(out/name, names=True, delimiter=',', dtype=None, encoding='utf-8')

    ramps, edges = data('ramps.csv')[:100], data('edge.csv')
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.6, 3.85), layout='constrained',
                               gridspec_kw={'width_ratios': [1.45, 1]})
    for axis in (a,b):
        axis.spines[['top','right']].set_visible(False)
        axis.grid(axis='y', alpha=.2)
        axis.set_axisbelow(True)
    a.set_title('A   Which peak is plotted?', loc='left', weight='bold')
    a.plot(ramps['label'], ramps['largest'], color='#087e85', lw=2.2, label='Maximum within 100')
    a.plot(ramps['label'], ramps['first'], color='#bb4b22', lw=1.8, label='First local peak')
    a.scatter(ramps['label'], ramps['paper'], s=12, facecolor='none', edgecolor='#172339',
              lw=.8, label='Figure 2', zorder=3)
    a.set(xlabel='Switching time', ylabel='Logarithmic negativity (bits)', xlim=(0,10))
    a.legend(frameon=False)
    b.set_title('B   Infinite chain, c = 0.1', loc='left', weight='bold')
    b.axvline(500, color='#545e70', lw=1, ls='--', label='Paper: n = 500')
    b.bar(edges['n'], edges['log2_negativity']*1e6, color='#087e85')
    b.set(xticks=range(499,511,2), xlabel='Site n paired with site 1',
          ylabel='Peak in search window (millionths of a bit)')
    b.legend(frameon=False)
    fig.savefig(out/'peaks.png', dpi=150)
    plt.close(fig)


def run(out, directory=None):
    out.mkdir(exist_ok=True, parents=True)

    def save(name, data):
        (out/name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')

    def table(name, columns, rows):
        with (out/name).open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(columns.split())
            writer.writerows(rows)

    src = extract(directory) if directory else json.loads((BASE/'heights.json').read_text())
    (out/'heights.json').write_text(json.dumps(src)+'\n')
    curves, quench = compare_quench(src)
    ramp_rows, comparison = switches(src)
    table('quench.csv', 'geometry c time visible paper simulated diff natural_log', curves)
    table('ramps.csv', 'rule label paper first_delay first first_diff peak_delay largest largest_diff sampled sampled_diff', ramp_rows)
    table('rounding.csv', 'dt count selection matches mean_abs_eps max_abs_eps', discrete_checks(src))
    table('front.csv', 'geometry n estimated_t peak_t peak abs_change_8192', distances())
    table('edge.csv', 'n time signed_log2 log2_negativity', edge())
    table('markov.csv', 'geometry c interpretation beta5 log2_shift paper_peak local_peak diff mae', noisy_peaks(src))
    save('metrics.json', dict(source_sha256=HASHES, quench=quench, calibration=calibration(curves),
                              ramps=comparison, high_precision=independent_check(), paper_reproduced=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='unpacked arXiv v3 EPS directory (or use archived heights)')
    parser.add_argument('--output', type=Path, default=BASE)
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    run(args.output, args.source)
    if args.plot:
        plot(args.output)
