"""Replay digitized gateset controls without fitting them to measured outputs."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/'results/robust-waveforms-20261215'
THETA = 2*np.arcsin(np.sqrt(np.arange(11)/10))
DELTA = np.arange(-39, 40)/20
METRICS = ('c0_sq', 'cx_sq', 'cy_sq', 'cz_sq', 'log10_error')


def controls(source, n):
    time = (np.arange(n)+.5)/n-.5
    curves = {(k, v): [] for k in range(11) for v in ('A', 'phase')}
    with (source/'pulse.csv').open() as f:
        for r in csv.DictReader(f):
            curves[int(r['k']), r['variable']].append((float(r['time_over_T']), float(r['value'])))
    def read(k, v):
        x, y = np.array(curves[k, v]).T
        if (np.diff(x) <= 0).any() or abs(x[0]+.5) > .0001 or abs(x[-1]-.5) > .0001:
            raise ValueError('Invalid time axis')
        return np.interp(time, x, y)
    paper = np.array([[read(k, v) for k in range(11)] for v in ('A', 'phase')])
    with np.load(source/'local.npz', allow_pickle=False) as z:
        if not np.allclose(z['theta'], THETA, atol=1e-8, rtol=0):
            raise ValueError('Local pulses use different rotations')
        local = np.array([[np.interp(time*2*np.pi, z['time'], y) for y in z[key]]
                          for key in ('amplitude', 'phase')])
    rect = np.zeros_like(paper)
    rect[0] = THETA[:, None]/(2*np.pi)
    return {'paper_pulse': paper, 'archived_model': local, 'rectangular': rect}


def propagate(pulses, delta=DELTA):
    """Left multiply the first SU(2) column by each exact midpoint propagator."""
    amp, phase = pulses
    n = amp.shape[1]
    a = np.ones((len(amp), len(delta)), complex)
    b = np.zeros_like(a)
    c, s = np.cos(amp*np.pi/n), np.sin(amp*np.pi/n)
    for j in range(n):
        t = 2*np.pi*((j+.5)/n-.5)
        h = -1j*s[:, j, None]*np.exp(1j*(phase[:, j, None]+delta*t))
        a, b = c[:, j, None]*a - h.conj()*b, h*a + c[:, j, None]*b
    return np.stack((a.real, -b.imag, b.real, -a.imag), axis=-1)


def observables(q):
    target = np.zeros((11, 1, 4))
    target[:, 0, 0] = np.cos(THETA/2)
    target[:, 0, 1] = np.sin(THETA/2)
    # Half the squared chord equals 1-Tr(U_target^dagger U)/2 for SU(2).
    infidelity = .5*np.sum((q-target)**2, axis=-1)
    return dict(zip(METRICS, [*np.moveaxis(q*q, -1, 0),
                               np.log10(np.maximum(infidelity, 1e-300))])), infidelity


def run(source, dest):
    fine = {k: propagate(v) for k, v in controls(source, 4096).items()}
    coarse = propagate(controls(source, 2048)['paper_pulse'])
    # Additional resolution check for the much more sensitive logarithmic panel.
    finer = propagate(controls(source, 8192)['paper_pulse'])
    delta_error = float(np.max(abs(fine['paper_pulse']-coarse)))
    # Open Figure 5 and the lower panel of Figure 6 only after the simulation.
    values, means = {}, {}
    for method, q in fine.items():
        values[method], inf = observables(q)
        means[method] = float(inf[:, abs(DELTA) <= .4].mean())
    check = observables(finer)[0]
    training = abs(DELTA) <= .4
    log_diff = check['log10_error'] - values['paper_pulse']['log10_error']
    changes = 0
    summary = {region: {m: dict(total=0, readable=0, hits=0, max_error=0.)
                        for m in METRICS} for region in ('training', 'outside')}
    rows, seen = [], set()
    with (source/'reference.csv').open() as f:
        for r in csv.DictReader(f):
            k, d, m = int(r['k']), float(r['delta']), r['metric']
            i = int(np.searchsorted(DELTA, d))
            if not 0 <= k < 11 or i >= len(DELTA) or DELTA[i] != d or (k, d, m) in seen:
                raise ValueError('Invalid grid or duplicate')
            seen.add((k, d, m))
            region = 'training' if abs(d) <= .4 else 'outside'
            stats = summary[region][m]
            stats['total'] += 1
            r.update(region=region, **{name: float(v[m][k, i]) for name, v in values.items()})
            bands = [(float(r['low'+suffix]), float(r['high'+suffix]))
                     for suffix in ('', '2') if r['low'+suffix]]
            for method in values:
                r[method+'_inside'] = ''
            if bands:
                center = (bands[0][0]+bands[-1][1])/2
                diff = r['paper_pulse']-center
                for method in values:
                    r[method+'_inside'] = any(lo <= r[method] <= hi for lo, hi in bands)
                hit = r['paper_pulse_inside']
                if region == 'training':
                    changes += int(hit != any(lo <= check[m][k, i] <= hi for lo, hi in bands))
                stats['readable'] += 1
                stats['hits'] += int(hit)
                for method in ('archived_model', 'rectangular'):
                    key = method+'_hits'
                    stats[key] = stats.get(key, 0)+int(r[method+'_inside'])
                stats['max_error'] = max(stats['max_error'], abs(diff))
                r.update(paper=center, difference=diff)
            else:
                r.update(paper='', difference='')
            rows.append(r)
    if len(rows) != 11*79*5:
        raise ValueError('Incomplete grid')
    metrics = dict(paper_reproduced=False, steps=4096, angles=11, max_step_difference=delta_error,
                   converged=delta_error < 1e-4, training_mean_infidelity=means,
                   max_norm_error=float(max(np.max(abs((q*q).sum(-1)-1)) for q in fine.values())),
                   resolution_check=dict(steps=8192, training_decisions_changed=changes,
                                         max_training_log10_change=float(abs(log_diff[:, training]).max())),
                   results=summary)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    with dest.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    run(SOURCE, p.parse_args().output)
