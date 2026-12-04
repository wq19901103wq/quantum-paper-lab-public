"""Wu et al. (arXiv:2212.02336v2), analytic fixed-feedback reference.

Reuses the BHM operators used by measurement-feedback PPO. Computes both the
ordinary K eigenvector described in the paper and the generalized eigenproblem
actually minimizing <L†L>/Tr(L†L). Propagation follows Eqs. (2)-(4), with Gaussian
innovations, not exact finite-strength Kraus outcome sampling. Initial-state
sampling and coefficient scale are unspecified by the paper and explicit here.
"""
import argparse
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(variable, "1")

import numpy as np
from scipy.linalg import eigh, null_space

from measurement_feedback import bhm_operators


def coefficients(basis, feedback, target, strength):
    operators = np.concatenate([
        np.sqrt(strength) * np.array([np.diag(x) for x in basis.T]),
        -1j * feedback,
    ])
    projected = operators @ target
    k = (projected.conj() @ projected.T).real
    gram = np.einsum('aij,bij->ab', operators.conj(), operators).real
    results = {}
    for name, metric in [('ordinary_K', None), ('trace_normalized', gram)]:
        values, vectors = eigh(k, metric)
        theta = vectors[:, 0]
        theta /= np.linalg.norm(theta)
        if theta[0] < 0:
            theta = -theta
        loss = float(theta @ k @ theta)
        results[name] = dict(theta=theta.tolist(), eigenvalues=values.tolist(),
                             unnormalized_ground_loss=loss,
                             trace_normalized_loss=loss / float(theta @ gram @ theta))
    return results


def analytic_reference(basis, feedback, target, strength, interaction):
    """Paper K-eigenvector reference; fix the stated beta1=0 degeneracy at U=0."""
    result = coefficients(basis, feedback, target, strength)['ordinary_K']
    if interaction == 0:
        operators = np.concatenate([np.sqrt(strength) * np.array([
            np.diag(x) for x in basis.T]), -1j * feedback])
        projected = operators @ target
        # Wu's two zero modes belong to the complex Hermitian correlation
        # matrix. Taking Re(K) first restricts theta to real coefficients and
        # leaves only one zero mode; do not impose two modes on that matrix.
        k = projected.conj() @ projected.T
        values, vectors = eigh(k)
        zeros = vectors[:, np.abs(values) < 1e-10]
        combination = null_space(zeros[4:5])
        if zeros.shape[1] != 2 or combination.shape != (2, 1):
            raise ValueError('Unexpected U=0 K nullspace; cannot pick paper beta1=0 reference')
        theta = (zeros @ combination)[:, 0]
        theta *= np.exp(-1j * np.angle(theta[0]))
        if np.max(np.abs(theta.imag)) > 1e-10:
            raise ValueError('The beta1=0 null direction must give real physical coefficients')
        theta = theta.real
        theta /= np.linalg.norm(theta)
        if theta[0] < 0:
            theta = -theta
        gram = np.einsum('aij,bij->ab', operators.conj(), operators).real
        loss = float(np.linalg.norm(projected.T @ theta) ** 2)
        result.update(theta=theta.tolist(), eigenvalues=values.tolist(),
                      real_coefficient_eigenvalues=eigh(k.real, eigvals_only=True).tolist(),
                      unnormalized_ground_loss=loss,
                      trace_normalized_loss=loss / float(theta @ gram @ theta),
                      beta1_zero=True, correlation_matrix='complex Hermitian K; beta1=0 then real phase')
    else:
        result['beta1_zero'] = False
    result['scale_convention'] = 'unit Euclidean norm; paper scale not specified'
    return result


def propagate(basis, hamiltonian, feedback, target, theta, *, count, seed, dt, strength, steps):
    rng = np.random.default_rng(seed)
    # Uniform Fock starts are a local sensitivity setting, not published starts.
    starts = rng.integers(len(basis), size=count)
    psi = np.eye(len(basis), dtype=complex)[starts]
    observable = basis @ theta[:4]
    fixed_feedback = np.einsum('a,aij->ij', theta[4:], feedback)
    energy = np.empty((steps + 1, count))
    fidelity = np.empty_like(energy)
    norm_error = 0.
    for step in range(steps + 1):
        energy[step] = np.einsum('bi,ij,bj->b', psi.conj(), hamiltonian, psi).real
        fidelity[step] = np.abs(psi @ target.conj()) ** 2
        if step == steps:
            break
        mean = np.abs(psi) ** 2 @ observable
        dw = rng.normal(size=count) * np.sqrt(dt)
        record = mean + dw / (np.sqrt(8 * strength) * dt)
        centered = observable - mean[:, None]
        exponent = -2 * strength * dt * centered ** 2 + np.sqrt(2 * strength) * centered * dw[:, None]
        exponent -= exponent.max(axis=1, keepdims=True)
        psi *= np.exp(exponent)
        psi /= np.linalg.norm(psi, axis=1, keepdims=True)
        values, vectors = np.linalg.eigh(hamiltonian + record[:, None, None] * fixed_feedback)
        amplitudes = np.einsum('bji,bj->bi', vectors.conj(), psi)
        amplitudes *= np.exp(-1j * dt * values)
        psi = np.einsum('bij,bj->bi', vectors, amplitudes)
        norm_error = max(norm_error, float(np.max(np.abs(np.linalg.norm(psi, axis=1) - 1))))
    return dict(initial_fock_indices=starts, energy=energy, fidelity=fidelity), norm_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=61301)
    parser.add_argument('--scales', type=float, nargs='+', default=[.25, 1., 4.])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    run = dict(status='running', command=sys.argv, seed=args.seed,
               source='https://arxiv.org/abs/2212.02336v2', training_performed=False,
               initial_state='uniformly sampled number-basis states (local choice)',
               scales=args.scales, scale_convention='multiply unit Euclidean norm ordinary-K eigenvector',
               dt=.1, strength=.1, steps=500, gamma_time=5.,
               selection='all trajectories and lowest-energy half reported separately',
               scope='analytic reference reconstruction and scale sensitivity; no Bayesian optimization',
               paper_reproduced=False, platform=platform.platform())
    (args.output / 'run.json').write_text(json.dumps(run, indent=2) + '\n')
    cases = []
    for particles in (3, 4):
        for interaction in (0., 5.):
            basis, _, kinetic, potential, feedback = bhm_operators(particles, interaction=interaction)
            hamiltonian = kinetic + potential
            energies, vectors = eigh(hamiltonian)
            target = vectors[:, 0]
            analytic = coefficients(basis, feedback, target, .1)
            count = 20 if interaction == 0 else 200
            case = dict(particles=particles, sites=4, interaction=interaction,
                        ground_energy=float(energies[0]), dimension=len(basis), analytic=analytic,
                        trajectories=count, scale_results=[])
            for scale in args.scales:
                theta = np.asarray(analytic['ordinary_K']['theta']) * scale
                arrays, norm_error = propagate(basis, hamiltonian, feedback, target, theta,
                    count=count, seed=args.seed + particles, dt=.1, strength=.1, steps=500)
                name = f'N{particles}-U{interaction:g}-scale{scale:g}.npz'
                np.savez_compressed(args.output / name, **arrays)
                final = arrays['energy'][-1]
                selected = np.argsort(final)[:count // 2]
                row = dict(scale=scale, file=name, all_mean_energy=float(final.mean()),
                           all_energy_sd=float(final.std(ddof=1)),
                           all_mean_fidelity=float(arrays['fidelity'][-1].mean()),
                           lowest_half_mean_energy=float(final[selected].mean()),
                           lowest_half_mean_fidelity=float(arrays['fidelity'][-1, selected].mean()),
                           max_norm_error=norm_error)
                case['scale_results'].append(row)
                print(json.dumps(dict(particles=particles, interaction=interaction, **row)), flush=True)
            cases.append(case)
            (args.output / 'metrics.json').write_text(json.dumps(dict(cases=cases, paper_reproduced=False), indent=2) + '\n')
    run.update(status='passed', wall_seconds=time.perf_counter() - started,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (args.output / 'run.json').write_text(json.dumps(run, indent=2) + '\n')


if __name__ == '__main__':
    main()
