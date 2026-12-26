"""Sørensen and Mølmer, quant-ph/0002024. Times in units of 1/nu."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm
from scipy.optimize import root

import sorensen_molmer_gate as gate

BASE = gate.BASE.parent / 'thermal-ion-gate-20261226'
NAMES = ('ours', 'milburn', 'carrier', 'ld', 'sum')


def extract(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != gate.SOURCE_SHA:
        raise ValueError('unexpected TeX source')
    with tarfile.open(source) as tf:
        data = {}
        for name in NAMES:
            raw = tf.extractfile(name+'.eps').read().decode('latin1')
            paths = data[name] = []
            for block in re.split(r'^LT\d+\s*$', raw, flags=re.M)[1:]:
                points = []
                for a, b, op in re.findall(r'^(-?\d+) (-?\d+) (M|R|L|V|CircleF)$', block, re.M):
                    x, y = int(a), int(b)
                    if op in ('R', 'V'):
                        x += points[-1][0]
                        y += points[-1][1]
                    points.append([x, y])
                paths.append(points)
        return data


def propagate(times, cutoff, linear=False, tol=2e-11, resolved=False):
    """Solve one period in the oscillator interaction picture, then compose.
    The triplet basis is gg, symmetric single excitation, ee.
    """
    eta, omega, delta, mean = (.1, .177, .95, 2) if linear else (.2, .02, .9, 5)
    n = np.arange(cutoff)
    a = np.diag(np.sqrt(n[1:]), 1)
    z = 1j * eta * (a + a.T)
    d = np.eye(cutoff) + z if linear else expm(z)
    size = 3 * cutoff
    period = 2 * np.pi / delta

    def rhs(t, flat):
        phase = np.exp(1j * n * t)
        v = (-1j * np.sqrt(2) * omega * np.cos(delta*t)) * phase[:, None] * phase.conj()
        up, down = v*d, v*d.conj().T
        g, s, e = flat.reshape(3, cutoff, size)
        return np.vstack([down@s, up@g + down@e, up@s]).ravel()

    sol = solve_ivp(rhs, (0, period), np.eye(size, dtype=complex).ravel(),
                    method='DOP853', dense_output=True, rtol=tol, atol=tol*.01)
    if not sol.success:
        raise RuntimeError(sol.message)
    u = np.exp(-1j*np.tile(n, 3)*period)[:, None] * sol.y[:, -1].reshape(size, size)
    eig, basis = np.linalg.eig(u)
    # Columns are initial thermal number states weighted by sqrt(probability).
    weights = np.sqrt((mean/(mean+1))**n/(mean+1))
    start = np.linalg.inv(basis)[:, :cutoff] * weights
    fidelity, norms, contributions = [], [], []
    for k, frac in zip(*np.divmod(times, period)):
        w = sol.sol(frac).reshape(size, size)
        state = w @ (basis @ ((eig**int(k))[:, None] * start))
        g, _, e = state.reshape(3, cutoff, cutoff)
        # Final free oscillator phases cancel in the trace over motion.
        fidelity.append(np.vdot(g+1j*e, g+1j*e).real/2)
        if resolved:
            contributions.append(np.sum(abs(g+1j*e)**2, axis=0)/2)
        norms.append(np.vdot(state, state).real)
    details = dict(cutoff=cutoff, tail=float((mean/(mean+1))**cutoff),
                   max_norm_drift=float(np.max(np.abs(norms-weights@weights))))
    if resolved:
        return np.array(fidelity), details, np.array(contributions)
    return np.array(fidelity), details

def spectator(count):
    """Dimensionless axial Coulomb chain, in units of the trap frequency."""
    def distances(x):
        dx = x[:, None] - x
        return dx, np.abs(dx) + np.eye(count)

    def force(x):
        dx, r = distances(x)
        return x - (dx/r**3).sum(axis=1)

    def hessian(x):
        _, r = distances(x)
        s = 2/r**3
        return np.diag(1 + s.sum(axis=1)) - s

    # Start with the continuum density proportional to 1-u^2.
    q = (np.arange(count)+.5)/count
    start = 2*np.sin(np.arcsin(2*q-1)/3) * (3*count*np.log(count))**(1/3)
    x = root(force, start, jac=hessian, tol=1e-12).x
    if np.max(np.abs(force(x))) > 1e-8 or np.any(np.diff(x) <= 0):
        raise RuntimeError('equilibrium not resolved')
    freq2, vectors = np.linalg.eigh(hessian(x))
    r = 1/np.sqrt(freq2)
    direct = (freq2[1:]+1)/(freq2[1:]-1)**2
    corr = (vectors**2).T @ (vectors**2) - 1/count
    diag = corr.diagonal()
    return np.array([2*direct @ r[1:]**2, direct @ r[1:], sum(r**4), sum(r**3),
                     r**2 @ corr @ r**2 + diag @ r**4, diag @ r**3])

def thermal_checks():
    from math import comb
    from scipy.optimize import brentq
    # Eq. (47) decreases strictly. On [0,b] each derivative in (47),(48)
    # has magnitude <= 1/4 for x = Gamma*(1+2*n_th)*tau/K, N=2.
    b = brentq(lambda x: gate.heating_fidelity_2ion(x)-.5, 0, 8)
    x = np.linspace(0, b, 100001)
    err = np.abs(gate.heating_fidelity_2ion(x)-(1+x/2)**(-.5))
    closed = max(abs(gate.heating_fidelity_many(2, s)-gate.heating_fidelity_2ion(s))
                 for s in np.linspace(0, b, 500))
    result = dict(x_at_half=b, max_grid_error=float(max(err)), closed_error=closed,
                  upper_bound=float(max(err)+b/400000), small_loss=[])
    # Compare (21) at (24) to (23), and (46) to the Table II linear term.
    n, mean, eta, heat = np.arange(150), 2, .01, 1e-5
    weights = (mean/(1+mean))**n/(1+mean)
    phase = np.pi/2*(1-gate.effective_rabi_ratio(n, eta)*(1+eta**2*(2*mean+1)))
    for N in [2, 4, 10, 20]:
        dist = np.array([comb(N, j)/2**N for j in range(N+1)])
        amp = dist @ np.exp(1j*np.outer((np.arange(N+1)-N/2)**2, phase))
        result['small_loss'].append(dict(N=N, eq21=1-weights@abs(amp)**2,
            eq23=np.pi**2*N*(N-1)/8*eta**4*mean*(mean+1),
            eq46=1-gate.heating_fidelity_many(N, heat), table_heating=N*heat/8))
    result['eq23_fig5'] = 1 - np.pi**2/4*.2**4*30
    result['eq16_average_loss'] = .177**2/.95**2
    return result


def rms(z):
    return float(np.sqrt(np.mean(z**2)))


def run(output, source=None, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    ref = BASE/'vertices.json'
    if source:
        data = extract(source)
        output.with_name(ref.name).write_text(json.dumps(data, separators=(',', ':'))+'\n')
    else:
        data = json.loads(ref.read_text())
    curves, rows, summary = {}, [], {}
    old = json.loads((gate.BASE/'metrics.json').read_text())
    metrics = dict(curves=summary, thermal=thermal_checks(),
                   legacy_max_eps=[c['max_eps_units'] for c in old['curve_stats']],
                   table1_us=old['table1_us'], table1_max_err_us=old['table1_max_err_us'],
                   fast_gate=old['fast_gate_K2'])
    def compare(name, path, x, f, origin, scale, offset=0, clipped=None):
        px, py = np.array(path).T
        y = offset + (py-origin)/scale
        if clipped is None:
            clipped = np.zeros(len(x), bool)
        e = f-y
        eps = abs(e)*scale
        curves[name] = (x, y, f)
        summary[name] = dict(points=len(x), within5=int(sum(eps<=5)), max_eps=float(max(eps)),
            rmse=rms(e), clipped=int(sum(clipped)), interior_rmse=rms(e[~clipped]))
        for rec in zip(px, py, x, y, f, e, eps, clipped, strict=True):
            rows.append([name, *rec])
        return y

    for key, label, step, delta, omega in [('ours','3a',10,.9,.1),('milburn','3b',1,.95,.177)]:
        paths = data[key]
        times = step*np.arange(1, len(paths[0])+1)
        gg, ee, ge = gate.two_ion_density(times, delta=delta, Omega=omega)
        for kind, path, vals in zip(['gg','ee','real','imag'], paths, [gg, ee, ge.real, ge.imag]):
            px, py = np.array(path).T
            edge = py == 900
            raw = (px-1050)/2760*(times[-1]-step)+step
            x = np.where(edge, raw, step*np.rint(raw/step))
            compare(label+'_'+kind, path, x, np.interp(x, times, vals), 1060, 1604, clipped=edge)

    # Integer rounding of x conceals the fast oscillations. Recover a single
    # regular grid per panel, interpolating the plotted segments only at cuts.
    for linear, key, times, low, high in [('linear', 'carrier', 233.6+.4*np.arange(89), 32, 48),
                                           ('full', 'ld', 20*np.arange(939), 60, 80)]:
        path = data[key][0]
        px, py = np.array(path).T
        flag = key == 'carrier'
        raw = (px-1230)/136.5+230 if flag else (px-350)/668/.00016
        edge = (py == 900) if flag else (((py == 300) & (px != 350)) | (px == 2354))
        j = np.rint((raw-times[0])/(times[1]-times[0])).astype(int)
        t = np.where(edge, raw, times[j])
        scale_x = 1 if flag else .00016
        x = t*scale_x
        scale = (900, 16380, .8) if flag else (300, 2526, .5)
        fine, details, parts = propagate(times, high, flag, resolved=True)
        coarse, _ = propagate(times, low, flag, tol=1e-10)
        f = np.interp(t, times, fine)
        y = compare('4_solid' if flag else '5_solid', path, x, f, *scale, clipped=edge)
        # Post-hoc diagnostic only. Same population rule in both panels.
        q = 2/3 if flag else 5/6
        keep = int(np.ceil(np.log(.01)/np.log(q)))
        short = np.interp(t, times, parts[:, :keep].sum(axis=1))
        normalized = short/(1-q**keep)
        details['posthoc'] = dict(initial_levels=keep, omitted=q**keep,
            within5=int(sum(abs(normalized-y)*scale[1] <= 5)),
            peak=[float(x[np.argmax(normalized)]), float(max(normalized))],
            raw_rmse=rms(short-y), normalized_rmse=rms(normalized-y))
        details.update(low=low, max_change=float(max(abs(fine-coarse))),
            max_x_eps=float(max(abs(raw-t))*(136.5 if flag else .00016*668)),
            peak=[float(x[np.argmax(f)]), float(max(f))],
            paper_peak=[float(x[np.argmax(y)]), float(max(y))])
        metrics[linear] = details
        if flag:
            peak = lambda a: np.where((np.diff(a)[:-1]>0) & (np.diff(a)[1:]<0))[0]+1
            details.update(peak_grid=peak(f).tolist(), paper_grid=peak(y).tolist())
            analytic = gate.epr_fidelity(*gate.two_ion_density(times, delta=.95, Omega=.177))
            analytic *= gate.carrier_fidelity(times)
            x2, y2 = np.array(data[key][1]).T
            edge = y2 == 900
            x2 = np.where(edge, (x2-1230)/136.5+230, times)
            compare('4_dashed', data[key][1], x2, np.interp(x2, times, analytic), *scale, clipped=edge)
        else:
            tail = x >= 2
            for kind, pts, factor in [('dotted', data[key][2], 1.), ('dashed', data[key][1], 2/1.9)]:
                w = (np.array(pts)[:, 0]-350)/668
                compare('5_'+kind, pts, w, gate.lamb_dicke_fidelity(w*factor), *scale)
                details[kind+'_tail_rmse'] = rms(gate.lamb_dicke_fidelity(x[tail]*factor)-f[tail])
                w = np.arange(3001)/1000
                profile = gate.lamb_dicke_fidelity(w*factor)
                details[kind+'_peak'] = [float(w[np.argmax(profile)]), float(max(profile))]

    counts = np.rint((np.array(data['sum'][0])[:, 0]-490)/28.72).astype(int)
    sigmas = np.array([spectator(n) for n in counts])
    for i, path in enumerate(data['sum']):
        compare('6_sigma'+str(i+1), path, counts, sigmas[:, i], 420, 1288)
    metrics['sigma100'] = sigmas[-1].tolist()
    metrics['max_minor_ratio'] = float(np.max(sigmas[:, 4:]/sigmas[:, 2:4]))
    with output.with_name('curves.csv').open('w', newline='') as fp:
        writer = csv.writer(fp, lineterminator='\n')
        writer.writerow(['curve','px','py','x','paper','computed','difference','abs_eps','clipped'])
        writer.writerows(rows)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    if plot:
        draw(curves, output.with_name('comparison.png'))
    return metrics

def draw(curves, dest):
    import matplotlib.pyplot as plt
    fig, panels = plt.subplots(3, 2, figsize=(11.5, 9), layout='constrained')
    colors = ['#145a78', '#bf462a', '#17967a', '#9c5b9e', '#a4700b', '#536283']
    info = [
        ('3a', 'Weak field', ['gg','ee','real','imag'], r'$\nu t$'),
        ('3b', 'Fast gate', ['gg','ee','real','imag'], r'$\nu t$'),
        ('4', 'Carrier oscillations', ['solid','dashed'], r'$\nu t$'),
        ('5', 'Thermal EPR fidelity', ['solid','dotted','dashed'], r'$|\tilde\Omega|t$'),
        ('6', 'Axial mode sums', ['sigma'+str(k) for k in range(1,7)], 'Ion count'),
    ]
    for ax, (fig_id, title, labels, xlabel) in zip(panels.flat, info):
        for i, label in enumerate(labels):
            x, y, f = curves[fig_id+'_'+label]
            ax.plot(x, f, color=colors[i], lw=1.25, label=label)
            ax.scatter(x, y, s=3, color='#192338', alpha=.35, linewidths=0)
        ax.set(title='Fig. '+fig_id+'   '+title, xlabel=xlabel)
        ax.legend(ncol=min(4,len(labels)), fontsize=8, frameon=False)
    ax = panels[-1, -1]
    for i, label in enumerate(['4_solid', '5_solid']):
        x, y, f = curves[label]
        ax.plot((x-x.min())/np.ptp(x), f-y, color=colors[i], lw=.95, label='Fig. '+label[0])
    ax.set(title='Integrated fidelity minus original solid line', xlabel='Fraction of visible time range')
    ax.legend(frameon=False)
    for ax in panels.flat:
        ax.grid(alpha=.14)
        ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Thermal ion gates     •     original vertices in gray, calculations in color')
    fig.savefig(dest, dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path)
    parser.add_argument('--output', type=Path, default=BASE/'metrics.json')
    parser.add_argument('--plot', action='store_true')
    args = parser.parse_args()
    run(args.output, args.source, args.plot)
