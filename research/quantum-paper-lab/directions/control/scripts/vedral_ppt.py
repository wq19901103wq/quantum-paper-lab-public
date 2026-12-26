"""Vedral and Plenio v2. Full two-qubit separable search and checks against the printed formulas."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import picos as pic
from scipy.optimize import minimize

import vedral_plenio_relative_entropy as vp


def pt(rho):
    return rho.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4)


def cone(sigma, fidelity=False, explicit_psd=False):
    """Full complex PPT set. The QRE cone enforces positivity of its second argument."""
    rho = pic.HermitianVariable("rho", 4)
    problem = pic.Problem()
    problem += pic.trace(rho) == 1
    problem += pic.partial_transpose(rho, 1, (2, 2)) >> 0
    if fidelity or explicit_psd:
        problem += rho >> 0
    if fidelity:
        problem.maximize = (pic.Constant(sigma) | rho).real
    else:
        problem.minimize = pic.quantrelentr(sigma, rho)
    sol = problem.solve(solver="qics", max_iterations=200, primals=None,
                        qics_params={"tol_gap": 1e-9, "tol_feas": 1e-9})
    info = sol.info["qics_info"]
    row = {k: info[k] for k in ("sol_status", "num_iter", "p_feas", "d_feas", "opt_gap")}
    raw = rho.np
    if raw is None:
        return dict(row, accepted=False), None
    values = np.linalg.eigvalsh(raw)
    ppt = np.linalg.eigvalsh(pt(raw))
    trace_error = abs(np.trace(raw)-1)
    floor = min(values[0], ppt[0], 0.)
    y = raw + (2e-14-floor)*np.eye(4)
    y /= y.trace().real
    value = np.trace(sigma @ y).real if fidelity else vp.rel_entropy(sigma, y)
    ok = (info["sol_status"] == "optimal" and max(-floor, trace_error, info['p_feas'],
          info['d_feas'], info['opt_gap']) <= 1e-8 and np.isfinite(value))
    row.update(accepted=bool(ok), trace_error=trace_error, spectrum=values.tolist(),
               pt_spectrum=ppt.tolist(), correction=np.linalg.norm(y-raw), value=value)
    return row, y


def states(angles):
    """Eqs. (47)–(49). Each row has 15 weight angles and four vectors of 16 angles."""
    phi = angles[:, :15]
    suffix = np.cumprod(np.cos(phi[:, ::-1]), axis=1)[:, ::-1]
    ones = np.ones((len(phi), 1))
    weights = (np.hstack((ones, np.sin(phi))) * np.hstack((suffix, ones)))**2
    alpha, beta, eta, mu = np.split(angles[:, 15:], 4, axis=1)
    a = np.stack((np.cos(alpha), np.sin(alpha)*np.exp(1j*eta)), axis=-1)
    b = np.stack((np.cos(beta), np.sin(beta)*np.exp(1j*mu)), axis=-1)
    kets = (a[..., :, None]*b[..., None, :]).reshape(len(phi), 16, 4)
    return kets.transpose(0, 2, 1) @ (weights[..., None]*kets.conj())


def gradient_search(sigma, start):
    h = 1e-7
    steps = np.vstack((np.zeros(79), h*np.eye(79)))
    constant = sum(vp.xlogx(x) for x in np.linalg.eigvalsh(sigma))

    def objective(x):
        ev, v = np.linalg.eigh(states(x+steps))
        weights = np.sum(v.conj() * (sigma @ v), axis=1).real
        values = constant - np.sum(weights*np.log(np.maximum(ev, 1e-14)), axis=1)
        return values[0], (values[1:]-values[0])/h

    res = minimize(objective, start, method="L-BFGS-B", jac=True,
                   options=dict(maxiter=1000, maxfun=625, ftol=1e-13, gtol=1e-8))
    y = states(res.x[None, :])[0]
    value = vp.rel_entropy(sigma, y)
    floor = min(np.linalg.eigvalsh(y)[0], np.linalg.eigvalsh(pt(y))[0])
    accepted = res.success and floor >= -1e-8 and abs(y.trace()-1) <= 1e-8 and np.isfinite(value)
    return dict(status=res.message, steps=res.nit, evaluations=res.nfev*80,
                min_eigenvalue=floor, accepted=bool(accepted),
                value=value if math.isfinite(value) else None)


def examples():
    for index, fn in enumerate((vp.example_1, vp.example_2), 1):
        for lam in (.3, .6, .9):
            yield f"ex{index}-{lam}", fn(lam)
    for a, b in ((.6, .2), (.7, .25)):
        yield f"ex3-{a}", vp.example_3(a, b)
    for a, b in ((.3, .1), (.4, .15)):
        sigma, rho = vp.example_4(a, b)
        yield f"ex4-{a}", (sigma, rho, vp.example_4_er(sigma, rho))


def printed(name, sigma, reference):
    """Literal v2 Eq. (56) and Eqs. (61)–(62), (65)–(66), including the repeated term in (61)."""
    if name.startswith("ex4"):
        return None  # Eqs. (67)–(72) only specify the matrices.
    if name.startswith("ex1"):
        return reference  # Eq. (56) is already used in example_1.
    a, b = sigma[0, 0], sigma[0, 3]
    if name.startswith("ex2"):
        lam = 2*b
        root = 1-2*lam*(1-lam/2)
        diag = 2*vp.xlogx(1-lam/2)
    else:
        root = 1-4*a*(1-a)-abs(b)**2
        diag = vp.xlogx(a)+vp.xlogx(1-a)
    z = (1+math.sqrt(max(0, root)))/2
    return vp.xlogx(z)+vp.xlogx(1-z)-diag


U = np.kron(np.array([[1, 1j], [1j, 1]]),
            np.array([[1, 1], [-1, 1]]))/2


def compare(rng, name, sigma, rho, reference):
    runs = [gradient_search(sigma, rng.uniform(0, 2*np.pi, 79)) for _ in range(3)]
    best = min((r['value'] for r in runs if r['accepted']), default=None)
    original, y = cone(sigma)
    transformed = U @ sigma @ U.conj().T
    rotated, z = cone(transformed)
    literal = printed(name, sigma, reference)
    row = dict(case=name, printed=literal, state_value=vp.rel_entropy(sigma, rho),
               spectral=reference, best79=best, ppt=original.get('value'),
               rotated=rotated.get('value'), original_fit=original, rotated_fit=rotated,
               rotated_imag_max=abs(transformed.imag).max(),
               matrix_distance=np.linalg.norm(y-rho) if y is not None else None,
               rotated_distance=np.linalg.norm(z-U@rho@U.conj().T) if z is not None else None,
               searches=runs)
    row['deltas'] = {k: row[k]-reference if row[k] is not None else None
                     for k in ('printed','state_value','best79','ppt','rotated')}
    row['original_supported'] = bool(original['accepted'] and best is not None and
                                     max(abs(row['deltas'][k]) for k in ('state_value', 'ppt', 'best79')) <= 1e-5)
    # Supplemental run on the full rotated set. Keep the first pass as the formal result.
    row['explicit_psd_diagnostic'] = cone(transformed, explicit_psd=True)[0]
    row['supported_state'] = bool(original['accepted'] and rotated['accepted'] and
                                 all(v is not None and abs(v) <= 1e-5
                                     for k,v in row['deltas'].items() if k!='printed'))
    return row


def pure(alpha):
    ket = np.array([alpha, 0., 0., math.sqrt(1-alpha**2)])
    sigma = np.outer(ket, ket)
    er, _ = cone(sigma)
    fidelity, _ = cone(sigma, fidelity=True)
    p = alpha**2
    entropy = -vp.xlogx(p)-vp.xlogx(1-p)
    eq42 = 4*p*(1-p)
    distance = 2-2*math.sqrt(fidelity['value'])
    return dict(alpha=alpha, entropy=entropy, er=er, fidelity=fidelity, eq42=eq42,
                er_difference=er['value']-entropy, bures=distance, difference=distance-eq42,
                eq45_excess=distance-entropy, eq46_excess=eq42-entropy,
                schmidt_fidelity=max(p, 1-p), proposed_fidelity=p*p+(1-p)**2)


def werner(f):
    bell = np.outer(vp.BELL_PSI_M, vp.BELL_PSI_M)
    sigma = f*bell + (1-f)*(np.eye(4)-bell)/3
    sol, _ = cone(sigma)
    expected = vp.werner_er(f)
    ef = vp.wootters_eof(f)
    return dict(f=f, er_nats=expected, ef_bits=ef, ppt=sol, difference=sol['value']-expected,
                gap_bits=ef-sol['value']/math.log(2))


def extract(svg, csv_path):
    """Read the page-44 plot box and both polylines from Poppler's SVG."""
    from xml.etree import ElementTree as ET
    import re
    paths = [p for p in ET.parse(svg).iter() if 'stroke-width' in p.attrib]

    def points(p):
        return np.array([float(x) for x in re.findall(r'[0-9.]+', p.get('d'))]).reshape(-1, 2)

    box = points(paths[0])
    left, bottom = box.min(axis=0)
    width, height = np.ptp(box, axis=0)
    with csv_path.open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(['curve', 'f', 'bits', 'df', 'dy'])
        for path in paths:
            if len(path.get('d')) < 3000:
                continue
            curve = 'EF' if 'stroke-dasharray' in path.attrib else 'ER'
            unit = float(path.get('stroke-width'))
            for x, y in points(path):
                out.writerow([curve, .5+.5*(x-left)/width, (y-bottom)/height,
                              .5*unit/width, unit/height])


def fig2(source, target):
    results = {'EF': [], 'ER': []}
    with source.open() as f, target.open('w', newline='') as g:
        out = csv.writer(g, lineterminator='\n')
        out.writerow(['curve','f','paper_bits','calculated_bits','difference','passes'])
        for row in csv.DictReader(f):
            key = row['curve']
            fn = vp.wootters_eof if key == 'EF' else lambda f: vp.werner_er(f)/math.log(2)
            x, y, dx, dy = [float(row[k]) for k in ('f','bits','df','dy')]
            ok = fn(max(.5, x-dx))-dy <= y <= fn(min(1, x+dx))+dy
            results[key].append((x, fn(x)-y, ok))
            out.writerow([key, x, y, fn(x), fn(x)-y, ok])
    if any(len(rows) < 200 for rows in results.values()):
        raise ValueError("incomplete Fig. 2")
    return {k: dict(count=len(rows), failed=[x for x, _, ok in rows if not ok],
                    worst=max(rows, key=lambda row: abs(row[1]))) for k, rows in results.items()}


def run(output, svg=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[1]/'results/vedral-ppt-20261226/fig2-points.csv'
    if svg:
        source = output.with_name('fig2-points.csv')
        extract(svg, source)
    figure = fig2(source, output.with_name('fig2.csv'))
    rng = np.random.default_rng(20261226)
    mixed = [compare(rng, name, *args) for name, args in examples()]
    states_pure = [pure(a) for a in (.2,.4,1/math.sqrt(2),.9)]
    separate, _ = cone(np.diag([.4, 0., 0., .6]))
    grid = [werner(f) for f in np.linspace(.4, 1., 61)]
    checks = dict(original_inputs=all(r['original_supported'] for r in mixed),
                  examples=all(r['supported_state'] for r in mixed),
                  printed=all(abs(r['deltas']['printed']) <= 1e-5 for r in mixed if r['printed'] is not None),
                  pure_er=all(r['er']['accepted'] and abs(r['er_difference']) <= 1e-5 for r in states_pure),
                  eq42=all(r['fidelity']['accepted'] and abs(r['difference']) <= 1e-5 for r in states_pure),
                  eq45=all(r['fidelity']['accepted'] and r['eq45_excess'] <= 1e-8 for r in states_pure),
                  eq46=all(r['eq46_excess'] <= 1e-8 for r in states_pure),
                  separable=separate['accepted'] and abs(separate['value']) <= 1e-6,
                  werner=all(r['ppt']['accepted'] and -1e-8 <= r['difference'] <= 1e-5 for r in grid),
                  plotted_order=all(r['gap_bits'] > 0 if .5 < r['f'] < 1
                                    else abs(r['gap_bits']) <= 1e-6 for r in grid),
                  figure=all(not r['failed'] for r in figure.values()))
    with output.with_name('examples.csv').open('w', newline='') as f:
        cols = ['case','printed','state_value','spectral','best79','ppt','rotated',
                'matrix_distance','rotated_distance','original_supported','supported_state']
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        writer.writerows(mixed)
    result = dict(paper_reproduced=all(checks.values()), checks=checks, examples=mixed,
                  pure=states_pure, separate=separate, grid=grid, figure=figure)
    output.write_text(json.dumps(result, indent=2, allow_nan=False, default=lambda x:x.item())+'\n')
    print(checks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--svg', type=Path)
    args = parser.parse_args()
    run(args.output, args.svg)
