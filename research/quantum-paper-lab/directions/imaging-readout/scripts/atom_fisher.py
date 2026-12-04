"""Poisson--Gaussian Fisher information, arXiv:2409.16856v1 Eqs. 1--9.

This reconstructs the equations with a public camera configuration; it is not
the authors' unpublished numerical implementation or confirmed Fig. 4 data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.stats import norm, poisson
from threadpoolctl import threadpool_limits


# Fig. 3, rows/columns at 10, 30, 50, 70, 90 pixels. Center is overwritten.
SN_OCCUPIED = np.array([[0, 1, 1, 0, 1], [1, 0, 0, 1, 0],
                        [0, 1, 1, 1, 0], [0, 1, 0, 0, 1],
                        [1, 0, 1, 1, 0]])


def pixel_pdf(q, lam, gain=.11, sigma=4., epsilon=1e-12):
    """Return p(q|lambda) and its analytic lambda derivative, in ADU units.

    Offset is omitted since translation does not change Fisher information.
    Poisson quantile tails and each Gaussian are truncated separately.
    """
    if lam <= 0 or gain <= 0 or sigma <= 0:
        raise ValueError('lambda, gain and sigma must be positive')
    lo = max(0, int(poisson.ppf(epsilon, lam)))
    hi = int(poisson.isf(epsilon, lam))
    k = np.arange(lo, hi + 1)
    p_k = poisson.pmf(k, lam)
    z = (np.asarray(q)[:, None] - k[None, :] / gain) / sigma
    gaussian = np.exp(-.5 * z*z) / (np.sqrt(2*np.pi) * sigma)
    gaussian[np.abs(z) > np.sqrt(-2*np.log(epsilon))] = 0
    return gaussian @ p_k, gaussian @ (p_k * (k / lam - 1))


def scalar_information(lam, gain=.11, sigma=4., dq=.1, epsilon=1e-12):
    lo = max(0, int(poisson.ppf(epsilon, lam)))
    hi = int(poisson.isf(epsilon, lam))
    margin = sigma * np.sqrt(-2*np.log(epsilon))
    q = np.arange(np.floor((lo/gain-margin)/dq),
                  np.ceil((hi/gain+margin)/dq) + 1) * dq
    p, dp = pixel_pdf(q, lam, gain, sigma, epsilon)
    integrand = np.divide(dp*dp, p, out=np.zeros_like(p), where=p > 0)
    return float(np.trapz(integrand, q)), float(np.trapz(p, q))


def psf_design(psf, size=101, positions=(10, 30, 50, 70, 90)):
    """PSF columns clipped at camera edges, without edge renormalization."""
    n = len(positions)
    design = np.zeros((size, size, n*n))
    radius = psf.shape[0] // 2
    if psf.shape != (2*radius+1, 2*radius+1):
        raise ValueError('PSF must be square with odd width')
    for row, y in enumerate(positions):
        for col, x in enumerate(positions):
            y0, y1 = max(0, y-radius), min(size, y+radius+1)
            x0, x1 = max(0, x-radius), min(size, x+radius+1)
            design[y0:y1, x0:x1, row*n+col] = psf[
                y0-y+radius:y1-y+radius, x0-x+radius:x1-x+radius]
    return design.reshape(size*size, n*n)


def fisher_matrix(design, pixel_information):
    return design.T @ (np.asarray(pixel_information)[:, None] * design)


def normal_threshold(mean, v0, v1):
    """Best single threshold for equal-prior N(0,v0) and N(mean,v1).

    This Gaussian conversion is an extra assumption, not a universal CR bound
    on binary classification error. Always predict one class is also allowed.
    """
    a, b = 1/v0 - 1/v1, 2*mean/v1
    c = -mean*mean/v1 - np.log(v1/v0)
    if abs(a) < 1e-14 * max(1/v0, 1/v1):
        roots = [-c/b] if b else [0.]
    else:
        roots = [float(z.real) for z in np.roots([a, b, c]) if abs(z.imag) < 1e-8]
    candidates = [(np.inf, 0., 1.), (-np.inf, 1., 0.)]
    candidates += [(t, float(norm.sf(t/np.sqrt(v0))),
                    float(norm.cdf((t-mean)/np.sqrt(v1)))) for t in roots]
    t, fp, fn = min(candidates, key=lambda x: x[1]+x[2])
    return {'threshold': t if np.isfinite(t) else None, 'fp': fp, 'fn': fn,
            'equal_prior_error': (fp+fn)/2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--psf', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--dose-max', type=int, default=240)
    parser.add_argument('--table-points', type=int, default=768)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    run = {'status': 'running', 'command': [sys.executable, *sys.argv],
           'paper_reproduced': False,
           'scope': 'Reconstruct Eqs. 1–9 and Fig. 3 NN/SN/AN geometry with public camera/PSF configuration; not confirmed original numerical data',
           'paper': 'https://arxiv.org/html/2409.16856v1',
           'config': {'gain_e_per_adu': .11, 'readout_sigma_adu': 4.,
                      'known_background_rate_e_per_pixel_second': .216,
                      'image_size': 101, 'psf_size': 81,
                      'positions': [10, 30, 50, 70, 90], 'nuisance_amplitudes': 24,
                      'dose_max_e_per_occupied_site': args.dose_max,
                      'dq_adu': .1, 'epsilon': 1e-12,
                      'table_points': args.table_points},
           'psf_file': str(args.psf), 'psf_sha256': hashlib.sha256(args.psf.read_bytes()).hexdigest(),
           'limitations': ['Public camera configuration unconfirmed as original paper configuration',
                          'Known deterministic dark background differs from resampled pixel Gamma dark-current in image simulator',
                          'Gaussian class approximation is not an unconditional bound on detection errors',
                          '25 amplitudes unknown; background, gain, offset and read noise treated as known']}
    (args.output/'run.json').write_text(json.dumps(run, indent=2)+'\n')
    psf = np.load(args.psf, allow_pickle=False)['psf81']
    if psf.shape != (81, 81) or np.any(psf < 0) or not np.isclose(psf.sum(), 1):
        raise ValueError('Unexpected author PSF')
    design = psf_design(psf)
    rate = 28000*.86*(1-np.sqrt(1-.65**2))/2
    dose = np.arange(1, args.dose_max+1, dtype=float)
    background = .216*dose/rate
    upper = float(background[-1]+dose[-1]*design.sum(axis=1).max())
    table_lam = np.geomspace(background[0]*.999, upper*1.001, args.table_points)
    with threadpool_limits(limits=1):
        table = np.array([scalar_information(lam) for lam in table_lam])
        interpolate = PchipInterpolator(np.log(table_lam), np.log(table[:, 0]), extrapolate=False)
        # Direct quadrature at independent log midpoints tests table interpolation.
        check_lam = np.sqrt(table_lam[:-1:3]*table_lam[1:][::3])
        direct = np.array([scalar_information(lam)[0] for lam in check_lam])
        rel = np.abs(np.exp(interpolate(np.log(check_lam)))/direct - 1)
        convergence_lam = np.geomspace(table_lam[0], table_lam[-1], 25)
        coarse = np.array([scalar_information(lam)[0] for lam in convergence_lam])
        fine = np.array([scalar_information(lam, dq=.05, epsilon=1e-14)[0]
                         for lam in convergence_lam])
        validation = {'interpolation_max_relative_difference': float(rel.max()),
                      'finer_quadrature_max_relative_difference': float(np.max(np.abs(coarse/fine-1))),
                      'truncated_mass_min': float(table[:, 1].min()),
                      'truncated_mass_max': float(table[:, 1].max())}
        if rel.max() > 1e-4 or np.max(np.abs(coarse/fine-1)) > 1e-4:
            run.update(status='failed', exit_code=1, numerical_checks=validation,
                       failure='Quadrature/table too coarse')
            (args.output/'run.json').write_text(json.dumps(run, indent=2)+'\n')
            raise RuntimeError(f'Quadrature/table too coarse: {validation}')
        print(json.dumps({'validation': validation}), flush=True)
        records, matrices = [], []
        for neighborhood, mask in [('NN', np.zeros((5, 5))),
                                   ('SN', SN_OCCUPIED), ('AN', np.ones((5, 5)))]:
            variances = []
            for occupied in [0, 1]:
                mask = mask.copy()
                mask[2, 2] = occupied
                spatial = design @ mask.ravel()
                one_class = []
                for k, b in zip(dose, background):
                    lam = b + k*spatial
                    matrix = fisher_matrix(design, np.exp(interpolate(np.log(lam))))
                    eigenvalues = np.linalg.eigvalsh(matrix)
                    if eigenvalues[0] <= 0:
                        raise ValueError('Fisher matrix is not positive definite')
                    target = np.zeros(25)
                    target[12] = 1
                    crb = float(np.linalg.solve(matrix, target)[12])
                    one_class.append(crb)
                    matrices.append(matrix)
                    records.append({'neighborhood': neighborhood, 'occupied': occupied,
                                    'dose_e': k, 'background_e_per_pixel': b,
                                    'crb_variance_e2': crb,
                                    'known_other_amplitudes_variance_e2': 1/matrix[12, 12],
                                    'min_eigenvalue': float(eigenvalues[0]),
                                    'condition_number': float(eigenvalues[-1]/eigenvalues[0])})
                variances.append(one_class)
                print(json.dumps({'neighborhood': neighborhood, 'occupied': occupied,
                                  'at_120_e_variance': one_class[min(119, len(dose)-1)]}), flush=True)
            # One record per dose; references have explicit hypotheses/units.
            for i, k in enumerate(dose):
                row = next(r for r in records if r['neighborhood'] == neighborhood and
                           r['occupied'] == 1 and r['dose_e'] == k)
                row['gaussian_classification'] = normal_threshold(k, variances[0][i], variances[1][i])
                if neighborhood == 'SN':
                    row['paper_sn_fit_variance_e2'] = float(4.183*k**.896+31.618)
                    row['paper_sn_fit_threshold_e'] = float(.391*k**.951+2.160)
    np.savez_compressed(args.output/'intermediates.npz', psf=psf, design=design,
                        table_lambda=table_lam, table_information=table[:, 0],
                        check_lambda=check_lam, check_direct=direct,
                        check_interpolation_relative_difference=rel,
                        convergence_lambda=convergence_lam, coarse=coarse, fine=fine,
                        fisher_matrices=np.stack(matrices), sn_occupied=SN_OCCUPIED)
    metrics = {'paper_reproduced': False, 'photon_rate_e_per_second': rate,
               'validation': validation, 'records': records,
               'psf_column_masses': design.sum(axis=0).tolist(),
               'elapsed_seconds': time.perf_counter()-started,
               'peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)}
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    for group, color in [('NN', 'C0'), ('SN', 'C1'), ('AN', 'C2')]:
        for state, style in [(0, '--'), (1, '-')]:
            rows = [r for r in records if r['neighborhood'] == group and r['occupied'] == state]
            axes[0].plot(dose, [r['crb_variance_e2'] for r in rows], style, color=color,
                         label=f'{group}, {"occupied" if state else "empty"}')
            if state:
                axes[1].semilogy(dose, [r['gaussian_classification']['fn'] for r in rows], color=color, label=f'{group} FN')
                axes[1].semilogy(dose, [r['gaussian_classification']['fp'] for r in rows], '--', color=color, label=f'{group} FP')
    axes[0].plot(dose, 4.183*dose**.896+31.618, ':k', label='Paper SN occupied fit')
    axes[0].set(xlabel='Expected photoelectrons / occupied site', ylabel='Variance bound (electrons squared)', title='Poisson–Gaussian Fisher, 25 unknown amplitudes')
    axes[1].set(xlabel='Expected photoelectrons / occupied site', ylabel='Conditional error probability', ylim=(1e-12, 1), title='Gaussian classes at CR variance (additional assumption)')
    for ax in axes:
        ax.legend(fontsize=7)
        ax.grid(alpha=.2)
    fig.savefig(args.output/'comparison.png', dpi=160)
    fig.savefig(args.output/'comparison.pdf')
    plt.close(fig)
    run.update(status='passed', exit_code=0, elapsed_seconds=time.perf_counter()-started)
    (args.output/'run.json').write_text(json.dumps(run, indent=2)+'\n')
    print(json.dumps({k: v for k, v in metrics.items() if k not in ['records', 'psf_column_masses']}), flush=True)


if __name__ == '__main__':
    main()
