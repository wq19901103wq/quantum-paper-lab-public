#!/usr/bin/env python3
"""Offline loss constraints for quant-ph/0207076v1; standard library only."""
import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path

from zhang_teleport import Optics, fidelity, victor_variance
from dataclasses import replace

REFERENCE = Path(__file__).resolve().parents[1] / 'results/zhang-pump-20261214/vertices.csv'
DIGEST = '574b16c18784cfd0ef5325ece025e61a0d9f993134275256213a13a99800f3df'
T = .10
C = .988 * .990**2 * .943
B = 1.475 / 5.4
AXES = {
    7: ((52.63, 368, 0, 160), (167.75, 11.13, 0, .025)),
    8: ((63.50, 368, 20, 160), (147.25, 11.13, 20, 140)),
    10: ((52.63, 343.75, 0, 120), (198.75, 11.13, -6, 14)),
    19: ((58.13, 368, 0, 60), (187.75, 11.13, .48, .72)),
}


def scale(value, axis):
    a, b, low, high = axis
    return low + (value-a)*(high-low)/(b-a)


def tolerance(fig):
    a, b, low, high = AXES[fig][1]
    return abs((high-low)/(b-a)) * (3 if fig == 19 else .5)


def load(path=REFERENCE):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('unexpected archived CSV version')
    data = {}
    for r in csv.DictReader(raw.decode().splitlines()):
        f = int(r['figure'])
        if f in AXES:
            point = tuple(scale(float(r[k]), axis) for k, axis in
                          zip(('eps_x', 'eps_y'), AXES[f]))
            data.setdefault((f, r['name']), []).append(point)
    return {k: sorted(v) for k, v in data.items()}


def interp(points, x, extrapolate=False):
    if not extrapolate and not points[0][0] <= x <= points[-1][0]:
        raise ValueError('outside archived gain support')
    i = max(1, min(bisect.bisect_left([p[0] for p in points], x), len(points)-1))
    (a, y), (b, z) = points[i-1:i+1]
    return y + (x-a)*(z-y)/(b-a)


def loss_from_gain(power, gain, e):
    if power <= 0 or gain <= 1 or e <= 0:
        raise ValueError('positive pump and gain above unity required')
    return 2*math.sqrt(e*power*.001)/(1-1/math.sqrt(gain))-T


def spectrum(power, loss, e, bandwidth=B):
    if power < 0 or loss < 0 or e <= 0 or bandwidth <= 0:
        raise ValueError('unphysical spectrum parameters')
    x = 2*math.sqrt(e*power*.001)/(T+loss)
    if x >= 1:
        raise ValueError('outside subthreshold model')
    eta = C*T/(T+loss)
    return (1-4*eta*x/((1+x)**2+bandwidth**2),
            1+4*eta*x/((1-x)**2+bandwidth**2))


def pair_loss(s_db, a_db):
    u, v = 1-10**(s_db/10), 10**(a_db/10)-1
    if not 0 < u < v:
        raise ValueError('invalid squeezing pair')
    eta = u*v/(v-u)
    return C*T/eta-T, eta


def loss_interval(s_db, a_db, tol):
    # eta increases with u and decreases with v; L reverses monotonicity.
    return (pair_loss(s_db-tol, a_db-tol)[0],
            pair_loss(s_db+tol, a_db+tol)[0])


def pair_diagnostics(power, s_db, a_db):
    loss, eta = pair_loss(s_db, a_db)
    u = 1-10**(s_db/10)
    q = 4*eta/u-2
    disc = q*q-4*(1+B*B)
    x = 2*(1+B*B)/(q+math.sqrt(disc)) if disc >= 0 else None
    e = x*x*(T+loss)**2/(4*power*.001) if x is not None and x < 1 else None
    by_e = {}
    for fixed in (.019, .021):
        xx = 2*math.sqrt(fixed*power*.001)/(T+loss)
        b2 = 4*eta*xx/u-(1+xx)**2
        by_e[str(fixed)] = dict(bandwidth_squared=b2,
                                bandwidth=math.sqrt(b2) if b2 > 0 else None,
                                subthreshold=xx < 1)
    return dict(power_mw=power, loss=loss, loss_interval=loss_interval(s_db, a_db, tolerance(10)),
                efficiency=eta, required_e_at_original_bandwidth=e, required_bandwidth=by_e)


def propagated(pair, xi, bob):
    optics = replace(Optics(), xi5=1., alpha_v=1.) if bob else Optics()
    s, a = [1+(v-1)*.985**2/(xi*xi*.988) for v in pair]
    return fidelity(victor_variance(s, a, optics), victor_variance(s, a, optics))


def common_bandwidth_scan(gains, diagnostics, data):
    """Feasibility only; central gain, exact branch tolerance intervals.

    Enumerate E=.019..026 by .00001. An empty scan is not an exclusion
    over continuous E or the full gain tolerance rectangle.
    """
    feasible = []
    pairs = list(zip(data[10, 'squeezed'], data[10, 'anti']))
    for i in range(701):
        e = .019+i*.00001
        low, high = 0., float('inf')
        for (p, s), (_, a) in pairs:
            if not gains[0][0] <= p <= gains[-1][0]:
                continue
            g = interp(gains, p)
            loss = loss_from_gain(p, g, e)
            x = 1-1/math.sqrt(g)
            eta = C*T/(T+loss)
            tol = tolerance(10)
            ulo, uhi = 1-10**((s+tol)/10), 1-10**((s-tol)/10)
            vlo, vhi = 10**((a-tol)/10)-1, 10**((a+tol)/10)-1
            low = max(low, 4*eta*x/uhi-(1+x)**2, 4*eta*x/vhi-(1-x)**2)
            high = min(high, 4*eta*x/ulo-(1+x)**2, 4*eta*x/vlo-(1-x)**2)
        if low <= high and high > 0:
            feasible.append(dict(e=e, bandwidth_interval=[math.sqrt(max(0., low)), math.sqrt(high)]))
    return dict(e_start=.019, e_stop=.026, e_step=.00001,
                gain_condition='central interpolated gain; no gain uncertainty scan',
                scope='six overlapping powers only; not full-curve or original-condition success',
                feasible_count=len(feasible), feasible=feasible)


def run(data):
    rows, diagnostics, joint = [], [], []
    gains = [(p, g) for p, g in data[8, 'gain'] if g < 140-1e-8]
    oldloss = data[7, 'loss']

    def add(fig, name, model, power, paper, value, condition, tol=None, status='ok'):
        delta = value-paper if value is not None else None
        tol = tolerance(fig) if tol is None and fig != 7 else tol
        rows.append(dict(figure=fig, series=name, model=model, power_mw=power,
                         paper=paper, calculated=value, delta=delta, tolerance=tol,
                         within=abs(delta) <= tol if delta is not None and tol is not None else None,
                         status=status, condition=condition))

    def prediction(power, e, mode):
        if power == 0:
            return (1., 1.)
        loss = interp([(p, loss_from_gain(p, g, e)) for p, g in gains], power)
        b = B if mode == 'HWHM' else 4*math.pi*1.475e6*.48/(299792458*(T+loss))
        return spectrum(power, loss, e, b)

    for e in (.019, .021):
        losses = [(p, loss_from_gain(p, g, e)) for p, g in gains]
        for p, l in losses:
            gl = interp(gains, p)
            low = loss_from_gain(p, gl+tolerance(8), e)
            high = loss_from_gain(p, gl-tolerance(8), e) if gl-tolerance(8) > 1 else None
            add(7, 'gain_inferred_loss', str(e), p, interp(oldloss, p, True), l,
                f'E={e}; L_interval=[{low},{high}]; fig7_extrapolated={p > oldloss[-1][0]}')
        for p, g in data[8, 'gain']:
            l = interp(oldloss, p, True)
            x = 2*math.sqrt(e*p*.001)/(T+l)
            clipped = g >= 140-1e-8
            add(8, 'gain_clipped' if clipped else 'gain_baseline', str(e), p, g,
                (1-x)**-2 if x < 1 else None,
                f'fig7_loss={l}; extrapolated={p > oldloss[-1][0]}; clipped={clipped}',
                status='clipped_lower_bound_only' if clipped else 'ok')
            if clipped:
                rows[-1]['within'] = None
        for mode in ('HWHM', 'length'):
            model = f'E={e}/{mode}'
            for name, index in (('squeezed', 0), ('anti', 1)):
                for p, paper in data[10, name]:
                    try:
                        value = 10*math.log10(prediction(p, e, mode)[index])
                        status = 'ok'
                    except ValueError as exc:
                        value, status = None, str(exc)
                    add(10, name, model, p, paper, value, 'same fig8-inferred loss; fixed figure10 optics', status=status)
                    l = interp(oldloss, p, True)
                    b = B if mode == 'HWHM' else 4*math.pi*1.475e6*.48/(299792458*(T+l))
                    baseline = 10*math.log10(spectrum(p, l, e, b)[index])
                    add(10, name+'_fig7_baseline', model, p, paper, baseline, 'old fig7-loss approximation')
            for xi in (.972, .990):
                for port in ('Bob', 'Victor'):
                    label = f'{model}/{port}/{xi}'
                    for p, paper in data[19, 'triangle']:
                        # Old protocol matches integer mW across distinct plots.
                        power = round(p)
                        try:
                            value = propagated(prediction(power, e, mode), xi, port == 'Bob')
                            status = 'ok'
                        except ValueError as exc:
                            value, status = None, str(exc)
                        add(19, 'triangle', label, p, paper, value,
                            f'matched_power_mw={power}; one common forward condition', status=status)

    for (p, s), (pa, a) in zip(data[10, 'squeezed'], data[10, 'anti']):
        if abs(p-pa) > 1e-8:
            raise ValueError('unpaired theoretical powers')
        diag = pair_diagnostics(p, s, a)
        diagnostics.append(diag)
        for e in (.019, .021):
            try:
                g = interp(gains, p)
                l = loss_from_gain(p, g, e)
                add(7, 'joint_pair_loss', str(e), p, l, diag['loss'],
                    f'paper column is fig8 loss; figure10_interval={diag["loss_interval"]}')
            except ValueError:
                pass
        if gains[0][0] <= p <= gains[-1][0]:
            g = interp(gains, p)
            llo, lhi = diag['loss_interval']
            # Outer bounds: monotone in both L and G. Their intersection
            # being empty is a sufficient exclusion, never a fit success.
            bounds = [((T+l)*(1-1/math.sqrt(gg)))**2/(4*p*.001)
                      for l in (llo, lhi) for gg in (g-tolerance(8), g+tolerance(8))]
            joint.append(dict(power_mw=p, e_outer_interval=[min(bounds), max(bounds)]))
    low = max(j['e_outer_interval'][0] for j in joint)
    high = min(j['e_outer_interval'][1] for j in joint)

    # Archived measured inputs are separate from the new forward prediction.
    measured = [{round(p): v for p, v in data[10, n]} for n in ('observed_s', 'observed_a')]
    for xi in (.972, .990):
        for port in ('Bob', 'Victor'):
            for p, paper in data[19, 'square']:
                power = round(p)
                pair = tuple(10**(m[power]/10) if power else 1. for m in measured)
                add(19, 'square_offline', f'{port}/{xi}', p, paper,
                    propagated(pair, xi, port == 'Bob'), 'archived measured figure10 inputs; offline only')

    summary = {}
    for r in rows:
        key = f'{r["figure"]}/{r["series"]}/{r["model"]}'
        g = summary.setdefault(key, dict(count=0, evaluated=0, within=0, max_abs_delta=None))
        g['count'] += 1
        if r['delta'] is not None:
            g['evaluated'] += 1
            g['max_abs_delta'] = max(g['max_abs_delta'] or 0., abs(r['delta']))
        g['within'] += r['within'] is True
    return dict(source='quant-ph/0207076v1', csv_sha256=DIGEST,
                model='fixed archived spectra and Gaussian teleportation; no fitting to figure19',
                tolerances={str(f): tolerance(f) for f in (8, 10, 19)},
                training_steps=0, paper_reproduced=False,
                joint_pair_diagnostics=diagnostics,
                common_e_constraints=dict(points=joint, intersection_lower=low, intersection_upper=high,
                    excluded=low > high, scope='outer intervals with interpolated gain; no interpolation uncertainty'),
                common_bandwidth_scan=common_bandwidth_scan(gains, diagnostics, data),
                comparisons=summary), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = run(load())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.with_name('comparison.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    args.output.write_text(json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    print(json.dumps(metrics['common_e_constraints'], ensure_ascii=False))


if __name__ == '__main__':
    main()
