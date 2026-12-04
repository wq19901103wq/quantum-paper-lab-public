"""Local two-level composite baseline for PRApplied 26, 034070, Appendix E3.

The paper gives neither the optimized pulses nor the search bounds/budget.
Equal durations, amplitude bound, DE settings and seeds below are LOCAL choices.
This does not reproduce Fig. 16 or the calibrated three-level DRAG comparison.
"""
import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import differential_evolution, minimize


def product(b, a):
    """Quaternion of U_b @ U_a, without conjugating complex-step arguments."""
    return np.concatenate((b[..., :1]*a[..., :1] - np.sum(b[..., 1:]*a[..., 1:], -1, keepdims=True),
        b[..., :1]*a[..., 1:]+a[..., :1]*b[..., 1:]+np.cross(b[..., 1:], a[..., 1:])), -1)


def coefficients(parameters, delta):
    """Exact equal-segment propagation, including the two frame rotations.

    parameters: [..., 2*n] with n amplitudes followed by n phases.
    delta: [K]. Return [..., K, 4] in the paper's interaction frame.
    H_rot=(I sigma_x + Q sigma_y - delta sigma_z)/2, T=2*pi.
    """
    x, d = np.asarray(parameters), np.asarray(delta)
    n = x.shape[-1]//2
    if not n or x.shape[-1] != 2*n or d.ndim != 1:
        raise ValueError('Expected 2*n amplitude/phase parameters and a 1D detuning grid.')
    shape = x.shape[:-1]+(len(d),)
    dtype = np.result_type(x, d, np.float64)
    q = np.zeros(shape+(4,), dtype=dtype); q[..., 0] = 1
    dt = 2*math.pi/n
    for k in range(n):
        a, p = x[..., k, None], x[..., n+k, None]
        norm = np.sqrt(a*a+d*d+0j) if np.iscomplexobj(x) else np.sqrt(a*a+d*d)
        angle = norm*dt/2
        scale = dt/2*np.sinc(angle/math.pi)
        later = np.stack((np.cos(angle), scale*a*np.cos(p), scale*a*np.sin(p), -scale*d), -1)
        q = product(later, q)
    rz = np.zeros_like(q); rz[..., 0] = np.cos(d*math.pi/2); rz[..., 3] = np.sin(d*math.pi/2)
    return product(rz, product(q, rz))


def objective(parameters, delta):
    c = coefficients(parameters, delta)
    return np.mean(c[..., 3]**2+(c[..., 0]-2**-.5)**2, -1)


def gradient(parameters, delta):
    # Entire objective is analytic in real amplitudes/phases. No abs/conjugates.
    perturbed = np.asarray(parameters, dtype=complex)[None, :]+1e-20j*np.eye(len(parameters))
    return objective(perturbed, delta).imag/1e-20


def quantities(c):
    transverse = np.sum(c[..., 1:3]**2, -1)
    return {'loss': c[..., 3]**2+(c[..., 0]-2**-.5)**2,
            'process_fidelity_xy': .5*(np.abs(c[..., 0])+np.sqrt(transverse))**2,
            'max_transfer': 4*transverse*(c[..., 0]**2+c[..., 3]**2)}


def summarize(c, inside):
    return {name: {scope: {'mean': float(v[s].mean()), 'min': float(v[s].min()), 'max': float(v[s].max())}
            for scope, s in [('training_range', inside), ('all_grid', slice(None))]}
            for name, v in quantities(c).items()}


def save_json(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    temporary.replace(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--reference', type=Path, required=True, help='Completed neural run with curves.npz')
    ap.add_argument('--lengths', type=int, nargs='+', default=[3, 4, 5])
    ap.add_argument('--seeds', type=int, nargs='+', default=[17, 29, 43])
    ap.add_argument('--generations', type=int, default=1000)
    ap.add_argument('--population-factor', type=int, default=15)
    ap.add_argument('--train-points', type=int, default=65)
    ap.add_argument('--max-amplitude', type=float, default=3.)
    ap.add_argument('--resume', action='store_true')
    a = ap.parse_args()
    if min(a.lengths) < 1 or a.train_points < 2 or a.max_amplitude <= 0:
        raise ValueError('Invalid pulse or training-grid settings.')
    reference_file = a.reference/'curves.npz'
    if json.loads((a.reference/'run.json').read_text())['status'] != 'passed':
        raise ValueError('Reference must be a completed run, not an active checkpoint.')
    ref_hash = hashlib.sha256(reference_file.read_bytes()).hexdigest()
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    config = {k: v for k, v in vars(a).items() if k not in ('output', 'resume')}
    config['reference'] = str(a.reference.resolve())
    if a.resume:
        run = json.loads((a.output/'run.json').read_text())
        if run['config'] != config or run['source_sha256'] != source_hash or run['reference_sha256'] != ref_hash:
            raise ValueError('Resume requires identical source, configuration and reference.')
        if run['status'] == 'passed':
            print('Already complete; outputs retained.'); return
    else:
        a.output.mkdir(parents=True, exist_ok=False)
        run = {'status': 'running', 'paper_reproduced': False, 'config': config,
               'command': [sys.executable, *sys.argv], 'source_sha256': source_hash,
               'reference_sha256': ref_hash, 'paper': 'doi:10.1103/4zzl-qbsf Appendix E3',
               'scope': 'local bounded two-level composite comparison, not original Fig.16 settings',
               'local_choices': ['equal durations summing to 60 ns; no inter-pulse gaps',
                    'amplitudes in [0,3] Omega_2pi units; phases in [-pi,pi]',
                    'fixed uniform quadrature on [-0.8,1.1], not stochastic NN batches',
                    'SciPy differential_evolution best1bin, deferred vectorized updates, Latin hypercube initialization',
                    'DE mutation (0.5,1), recombination 0.7, tol 1e-9, atol 1e-12',
                    'L-BFGS-B maxiter 2000, ftol 1e-14, gtol 1e-10, complex-step gradient',
                    'all seeds retained; per-length selection uses training loss only'],
               'versions': {'numpy': np.__version__, 'scipy': scipy.__version__, 'python': platform.python_version()}}
        save_json(a.output/'run.json', run)
    started = time.perf_counter()
    train_delta = np.linspace(-.8, 1.1, a.train_points)
    with np.load(reference_file, allow_pickle=False) as ref:
        delta = ref['delta'] if 'delta' in ref else ref['delta_dimensionless']
        neural = ref['neural_coefficients'].copy()
    inside = (delta >= -.8-1e-12) & (delta <= 1.1+1e-12)
    curves = {'delta': delta, 'delta_mhz_60ns': delta/.06, 'train_delta': train_delta,
              'neural_reference_coefficients': neural}
    rectangular = coefficients(np.array([.25, 0.]), delta)
    curves['rectangular_coefficients'] = rectangular
    records = {'neural_reference': summarize(neural, inside), 'rectangular': summarize(rectangular, inside)}
    all_searches, selected = [], {}
    for n in a.lengths:
        candidates = []
        bounds = [(0., a.max_amplitude)]*n+[(-math.pi, math.pi)]*n
        for seed in a.seeds:
            path = a.output/f'search-n{n}-seed{seed}.json'
            if path.exists():
                row = json.loads(path.read_text())
            else:
                tick = time.perf_counter()
                calls, individual_evaluations = 0, 0
                def vectorized(x):
                    nonlocal calls, individual_evaluations
                    calls += 1; individual_evaluations += x.shape[-1]
                    return objective(x.T, train_delta)
                def progress(x, convergence):
                    if calls % 100 == 0:
                        value = {'n': n, 'seed': seed, 'population_calls': calls,
                                 'training_loss': float(objective(x, train_delta)),
                                 'seconds': time.perf_counter()-tick}
                        save_json(a.output/'progress.json', value)
                        print(json.dumps(value), flush=True)
                global_result = differential_evolution(vectorized, bounds, seed=seed,
                    maxiter=a.generations, popsize=a.population_factor, tol=1e-9, atol=1e-12,
                    vectorized=True, updating='deferred', polish=False, callback=progress)
                global_seconds = time.perf_counter()-tick
                local_result = minimize(objective, global_result.x, args=(train_delta,), jac=gradient,
                    method='L-BFGS-B', bounds=bounds,
                    options={'maxiter': 2000, 'ftol': 1e-14, 'gtol': 1e-10, 'maxls': 40})
                use_local = local_result.fun <= global_result.fun
                optimum = local_result if use_local else global_result
                row = {'n': n, 'seed': seed, 'parameters': optimum.x.tolist(),
                    'training_loss': float(optimum.fun), 'selected_stage': 'local' if use_local else 'global',
                    'global': {'loss': float(global_result.fun), 'generations': int(global_result.nit),
                        'population_calls': calls, 'individual_evaluations': individual_evaluations,
                        'success': bool(global_result.success), 'message': str(global_result.message), 'seconds': global_seconds},
                    'local': {'loss': float(local_result.fun), 'iterations': int(local_result.nit),
                        'nfev': int(local_result.nfev), 'njev': int(local_result.njev),
                        'success': bool(local_result.success), 'message': str(local_result.message)},
                    'seconds': time.perf_counter()-tick}
                save_json(path, row)
                print(json.dumps({'completed_n': n, 'seed': seed, 'training_loss': row['training_loss']}), flush=True)
            name = f'composite_n{n}_seed{seed}'
            c = coefficients(np.array(row['parameters']), delta)
            curves[name+'_coefficients'] = c
            records[name] = summarize(c, inside)
            row['evaluation_key'] = name
            candidates.append(row); all_searches.append(row)
        best = min(candidates, key=lambda r: r['training_loss'])
        selected[str(n)] = {'seed': best['seed'], 'evaluation_key': best['evaluation_key']}
    np.savez_compressed(a.output/'curves.npz', **curves)
    metrics = {'paper_reproduced': False, 'records': records, 'searches': all_searches,
        'selected_by_training_loss': selected,
        'reference': 'completed local neural reference; no equal optimization-budget claim',
        'max_unitarity_error': max(float(np.max(np.abs(np.sum(c*c, -1)-1)))
            for key, c in curves.items() if key.endswith('_coefficients'))}
    save_json(a.output/'metrics.json', metrics)
    run.update(status='passed', search_seconds=sum(r['seconds'] for r in all_searches),
        current_invocation_seconds=time.perf_counter()-started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024))
    save_json(a.output/'run.json', run)
    print(json.dumps({'status': 'passed', 'selected_by_training_loss': selected}), flush=True)


if __name__ == '__main__':
    main()
