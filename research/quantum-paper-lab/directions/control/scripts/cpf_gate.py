"""Duan & Kimble, quant-ph/0309187v1, Eq. (1) and Fig. 2. Units kappa=1."""
import argparse
from collections import Counter
import csv
from functools import lru_cache
import json
from math import cos, sin, pi, sqrt
from pathlib import Path
import subprocess
import sys

import numpy as np

BASE = Path(__file__).resolve().parents[1]
REFERENCE = BASE / 'results/kimble-crosscheck-20261214/original.csv'
DT = .0125
A_VALUES = (1., .5, .25)
TIMES = (100, 120, 150, 180, 240)
LAB = (120, 25/8, 5.2/8)


def basis(j, k):
    """Track the two signed atomic amplitudes, without discarding global signs."""
    def reflect(p, x, y):
        return (-x if p == 'h' else x), y

    def rotate(theta, x, y):
        c, s = cos(theta/2), sin(theta/2)
        return c*x - s*y, s*x + c*y

    state = reflect(j, 1/sqrt(2), 1/sqrt(2))
    state = reflect(k, *rotate(pi/2, *state))
    return reflect(j, *rotate(-pi/2, *state))


def evolution(g, decay, h):
    """RK4 step as a 2 x 5 linear map of c, B, f_start, f_mid, f_end."""
    c, b, left, middle, right = np.eye(5)
    y = np.stack([c, b])
    matrix = np.array([[-.5, -g], [g, -decay]])

    def rhs(state, f):
        return matrix @ state - np.stack([f, np.zeros_like(f)])

    k1 = rhs(y, left)
    k2 = rhs(y + h*k1/2, middle)
    k3 = rhs(y + h*k2/2, middle)
    k4 = rhs(y + h*k3, right)
    return y + h/6 * (k1 + 2*k2 + 2*k3 + k4)


@lru_cache(maxsize=12)
def branch(T, g, decay, h=DT):
    """Integrate through T and then for 80/kappa with zero drive.

    Store T twice for the left and right limits of the reflected field.
    The two one-sided endpoint weights are both h/2.
    """
    n, m = round(T/h), round(80/h)
    if abs(n*h-T) + abs(m*h-80) > 1e-10:
        raise ValueError('step must divide both intervals')
    t = np.arange(n+m+1) * h
    pulse = np.exp(-((np.arange(2*n+1)*h/2 - T/2)/(T/5))**2)
    pulse /= sqrt(np.trapz(pulse[::2]**2, dx=h))
    step = evolution(g, decay, h)
    (p, q), (u, v) = step[:, :2].tolist()
    drive = np.zeros((2, n+m))
    drive[:, :n] = step[:, 2:] @ np.stack([pulse[:-1:2], pulse[1::2], pulse[2::2]])
    c, b = np.zeros((2, len(t)))
    x = y = 0.
    for i, (s, z) in enumerate(zip(*drive.tolist()), 1):
        x, y = p*x + q*y + s, u*x + v*y + z
        c[i], b[i] = x, y

    f = np.r_[pulse[::2], np.zeros(m+1)]
    r = f + np.insert(c, n, c[n])
    weights = np.full_like(f, h)
    weights[[0, n, n+1, -1]] *= .5
    power = float(weights @ (r*r))
    norm = sqrt(power)
    loss = float(2*decay * np.trapz(b*b, dx=h))
    return dict(t=np.insert(t, n, T), f=f, r=r, unit=r/norm, weights=weights,
                overlap=float((weights*f) @ r) / norm, power=power, loss=loss,
                tail_power=float(np.trapz(c[n:]**2, dx=h)),
                tail_loss=float(2*decay*np.trapz(b[n:]**2, dx=h)),
                final_energy=x*x+y*y, residual=1-power-loss-x*x-y*y)


def solve(a, T, g, gamma=1., h=DT):
    empty = branch(T, 0, 0, h)
    coupled = branch(T, g, a*gamma, h)
    m, n = empty['overlap'], coupled['overlap']
    e, c = empty['power'], coupled['power']
    return dict(a=a, T=T, g=g, gamma=gamma, F=((2-m+n)/4)**2,
                F_cond=(2-m*sqrt(e)+n*sqrt(c))**2/(4*(2+e+c)),
                Ps=coupled['loss'], amplitude_deficit=1-sqrt(c),
                empty_tail=empty['tail_power'], coupled_tail=coupled['tail_power'],
                loss_after_T=coupled['tail_loss'],
                residual=max(abs(k['residual']) for k in (empty, coupled)),
                final_energy=max(k['final_energy'] for k in (empty, coupled)))


def shape_scan(a):
    ref = branch(240, 6, a)
    for g in range(1, 7):
        wave = branch(240, g, a)
        w = wave['weights']
        ov = float((w*ref['unit']) @ wave['unit'])
        yield dict(g=g, a=a, phase=float(np.angle(wave['overlap'])),
                   signed_overlap=wave['overlap'], infidelity=max(0., 1-ov**2),
                   L2=sqrt(w @ (wave['unit']-ref['unit'])**2))


def peaks(wave):
    values = {}
    for name, y in [('input', wave['f']), ('empty', wave['unit'])]:
        i = abs(y).argmax()
        values[name, 'peak_time'] = float(wave['t'][i])
        values[name, 'amplitude'] = float(abs(y[i]))
    values['empty', 'delay'] = values['empty', 'peak_time']-values['input', 'peak_time']
    return values


def cases():
    return ([(T, 3, 1.) for T in TIMES] +
            [(120, g, 1.) for g in range(2, 7)] + [LAB])


def key(row):
    return tuple(row[k] for k in ('a', 'T', 'g', 'gamma'))


def check_rows(rows, reference):
    expected = Counter((a, *p) for a in A_VALUES[:2] for p in cases())
    for data in (rows, reference):
        if any(not np.isfinite(v) for r in data for v in r.values()):
            raise ValueError('non-finite solver value')
    if any(Counter(map(key, data)) != expected for data in (rows, reference)):
        raise ValueError('independent solvers must use the same 22 parameter rows')
    exact = {key(r): r for r in reference}
    return {k: max(abs(r[k]-exact[key(r)][k]) for r in rows) for k in ('F', 'Ps')}


def independent(name):
    return json.loads(subprocess.check_output(
        [sys.executable, '-B', str(BASE / 'scripts' / ('cpf_'+name+'.py'))]))


def compare(table, peak):
    """First access to figure data. Use a=1 throughout for scoring."""
    with REFERENCE.open() as f:
        data = [r for r in csv.DictReader(f) if r['figure'] in ('2a', '2b', '2c')]
    expected = {('2a', series, x) for series in ('input', 'empty')
                for x in ('amplitude', 'peak_time')}
    expected.update(('2b', 'F', str(T)) for T in TIMES)
    expected.update(('2c', 'Ps', str(g)) for g in range(2, 7))
    values = {(r['figure'], r['series'], r['x']): float(r['paper']) for r in data}
    if len(data) != 14 or values.keys() != expected or not all(map(np.isfinite, values.values())):
        raise ValueError('expected 14 digitized values')
    delay = values['2a', 'empty', 'peak_time'] - values['2a', 'input', 'peak_time']
    data += [dict(figure='2a', series='empty', x='delay', paper=delay),
             dict(figure='text', series='Pe', x='lab', paper=.008)]
    for item in data:
        fig, label, x, ref = (item[k] for k in ('figure', 'series', 'x', 'paper'))
        ref = float(ref)
        alt = empirical = None
        if fig == '2a':
            vals = [peak[label, x]] * 3
            tol = None if x == 'amplitude' else 2.
        else:
            if fig == '2b':
                params, scale, tol = (int(x), 3, 1.), 1., .0006
            elif fig == '2c':
                params, scale, tol = (120, int(x), 1.), 1., .004
            else:
                params, scale, tol = LAB, .25, .001
            rows = [table[(a, *params)] for a in A_VALUES]
            if fig == '2b':
                vals = [r['F'] for r in rows]
                alt = rows[0]['F_cond']
            else:
                vals = [r['Ps']*scale for r in rows]
                alt = rows[1]['amplitude_deficit']*scale
                empirical = scale/(1+2*params[1]**2/params[2])
        v, half, quarter = vals
        yield dict(figure=fig, series=label, x=x, paper=ref, main=v, delta=v-ref,
                   tolerance=tol, within=None if tol is None else abs(v-ref) <= tol,
                   half=half, delta_half=half-ref, quarter=quarter, delta_quarter=quarter-ref,
                   F_cond=alt if fig == '2b' else None, empirical=empirical,
                   amplitude_proxy=alt if empirical is not None else None)


def plot(path, comparisons, wave, atom):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.35))
    ink, blue, teal, gold = '#182a44', '#245db5', '#058474', '#bd5517'
    ax = axes[0]
    for values, name, color, style in [(wave['f'], 'Input', ink, '-'),
                                       (wave['unit'], 'Empty', blue, '--'),
                                       (atom['unit'], 'Coupled', teal, ':')]:
        ax.plot(wave['t'], abs(values), style, label=name, color=color, lw=2)
    markers = {(r['series'], r['x']): r['paper'] for r in comparisons if r['figure']=='2a'}
    ax.scatter([markers[k, 'peak_time'] for k in ('input', 'empty')],
               [markers[k, 'amplitude'] for k in ('input', 'empty')],
               s=36, facecolor='white', edgecolor=ink, label='Paper peaks', zorder=5)
    ax.set(xlabel=r'Time  $\kappa t$', ylabel='Normalized magnitude', xlim=(0, 240),
           ylim=(0, .185))
    for ax, panel, tol in zip(axes[1:], ['2b', '2c'], [.0006, .004]):
        group = sorted((r for r in comparisons if r['figure']==panel), key=lambda r: int(r['x']))
        x = [int(r['x']) for r in group]
        y = np.array([r['paper'] for r in group])
        ax.errorbar(x, y, yerr=tol, fmt='o', color=ink, capsize=3, label='Paper ± tolerance',
                    mfc='white', zorder=4)
        ax.plot(x, [r['main'] for r in group], 'o-', color=blue, label='Main (a = 1)')
        if panel == '2b':
            ax.plot(x, [r['F_cond'] for r in group], '--', color=gold, label='Joint normalization')
            ax.set(xlabel=r'Duration  $\kappa T$', ylabel='Shape fidelity F', ylim=(.986, 1.0002))
        else:
            ax.plot(x, [r['half'] for r in group], '--', color=teal, label='a = 1/2')
            ax.plot(x, [r['quarter'] for r in group], '-', color=gold, label='a = 1/4 (diagnostic)')
            ax.set(xlabel=r'Coupling  $g/\kappa$', ylabel=r'Loss probability $P_s$', ylim=(0, .425))
    for ax, title, loc in zip(axes, ['2a   Pulse shape', '2b   Fidelity', '2c   Photon loss'],
                              ['upper left', 'lower right', 'upper right']):
        ax.set_title(title, loc='left', color=ink, weight='bold', pad=12)
        ax.grid(axis='y', alpha=.2)
        ax.spines[['right', 'top']].set_visible(False)
        ax.legend(loc=loc, frameon=False, fontsize=8.5, ncol=2 if ax is axes[0] else 1)
    fig.tight_layout(w_pad=1.5)
    fig.savefig(path, dpi=165)
    plt.close(fig)


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(output):
    output.parent.mkdir(exist_ok=True, parents=True)
    truth = {j+k: basis(j, k) for j in 'hv' for k in 'hv'}
    error = max(abs(x-(-1 if state=='hh' else 1)/sqrt(2))
                for state, pair in truth.items() for x in pair)
    waves = [branch(240, 0, 0), branch(240, 3, 1)]
    fine = [solve(a, *p) for a in A_VALUES[:2] for p in cases()]
    coarse = [solve(a, *p, h=2*DT) for a in A_VALUES[:2] for p in cases()]
    solvers = {name: independent(name) for name in ('bins', 'spectrum')}
    checks = {name: check_rows(rows, fine) for name, rows in dict(rk4=coarse, **solvers).items()}
    if error > 1e-12 or any(max(v.values()) > (1e-6 if k=='rk4' else 1e-5)
                             for k, v in checks.items()):
        raise ArithmeticError((error, checks))
    # Fixed post-hoc sensitivity probe from the large-g empirical coefficient.
    from cpf_spectrum import solve as frequency
    probe = [solve(.25, *p) for p in cases()]
    probe_checks = {}
    for name, method in [('rk4', lambda *p: solve(*p, h=2*DT)), ('spectrum', frequency)]:
        independent_rows = [method(.25, *p) for p in cases()]
        probe_checks[name] = {k: max(abs(r[k]-s[k]) for r, s in zip(probe, independent_rows))
                              for k in ('F', 'Ps')}
        if max(probe_checks[name].values()) > (1e-6 if name=='rk4' else 1e-5):
            raise ArithmeticError(probe_checks)
    table = {key(r): r for r in fine + probe}
    shapes = [row for a in A_VALUES for row in shape_scan(a)]
    comparison = list(compare(table, peaks(waves[0])))
    counts = {}
    for fig in ('2a','2b','2c','text'):
        scored = [r for r in comparison if r['figure']==fig and r['tolerance'] is not None]
        counts[fig] = dict(total=len(scored), **{
            name: sum(abs(r[name]-r['paper']) <= r['tolerance'] for r in scored)
            for name in ('main', 'half', 'quarter')})
    write_csv(output.with_name('comparison.csv'), comparison)
    write_csv(output.with_name('branches.csv'), list(table.values()))
    plot(output.with_name('comparison.png'), comparison, *waves)
    metrics = dict(source='quant-ph/0309187v1', paper_reproduced=False,
                   truth=truth, max_basis_error=error, within_tolerance=counts,
                   main_a=1, diagnostic_a=[.5, .25], dt=DT, tail_duration=80,
                   max_balance_residual=max(r['residual'] for r in table.values()),
                   max_final_energy=max(r['final_energy'] for r in table.values()),
                   max_differences=checks, quarter_differences=probe_checks,
                   shape_scan=shapes, independent=solvers)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    print(counts, checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='metrics.json in a result directory')
    main(parser.parse_args().output)
