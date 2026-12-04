"""SNAP label optimization for arXiv:2506.03323v1, Eqs. (1)--(4).

Uses the published 5 x 3 Hilbert space, 32 quadratic spline coefficients,
290 ns duration and SciPy L-BFGS-B with JAX derivatives. Unpublished knots,
initial guesses, units and fidelity convention remain explicit local choices.
Photon number is conserved: five 3 x 3 propagators are the exact 15D model.
"""
import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(variable, '1')

import jax
jax.config.update('jax_enable_x64', True)
import jax.numpy as jnp
from jax.scipy.linalg import expm
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import minimize


@dataclass(frozen=True)
class Config:
    duration_us: float = .290
    chi_mhz: float = 5.
    xi_mhz: float = 200.
    frequency_factor: float = 2 * np.pi
    target_photon: int = 1  # Eq. (1): second of five logical levels, k=1,...,d.
    segments: int = 512
    fidelity: str = 'squared_trace'
    exponential: str = 'pade'


@jax.custom_jvp
def hermitian_step(phase_matrix):
    """exp(-i A) for Hermitian A, with a degeneracy-safe first derivative.

    The spectral divided difference is -i exp[-i(a+b)/2] sinc[(a-b)/2].
    It remains finite at equal eigenvalues; differentiating eigenvectors
    directly would introduce a singular 1/(a-b) at the zero-drive blocks.
    This changes only matrix-exponential evaluation, not the Hamiltonian.
    """
    eigenvalues, vectors = jnp.linalg.eigh(phase_matrix)
    return (vectors*jnp.exp(-1j*eigenvalues)) @ vectors.conj().T


@hermitian_step.defjvp
def _hermitian_step_jvp(primals, tangents):
    (matrix,), (tangent,) = primals, tangents
    eigenvalues, vectors = jnp.linalg.eigh(matrix)
    adjoint = vectors.conj().T
    unitary = (vectors*jnp.exp(-1j*eigenvalues)) @ adjoint
    left, right = eigenvalues[:, None], eigenvalues[None, :]
    divided_difference = (-1j*jnp.exp(-.5j*(left+right))
                          * jnp.sinc((left-right)/(2*jnp.pi)))
    # Inputs and physical tangents are Hermitian; symmetrize consistently
    # with eigh so the rule also describes the function off that subspace.
    tangent = .5*(tangent+tangent.conj().T)
    derivative = vectors @ (divided_difference*(adjoint @ tangent @ vectors)) @ adjoint
    return unitary, derivative


def spline_basis(segments, duration=.290):
    """Local open, uniform clamped quadratic knots; no endpoint-zero constraint."""
    degree, coefficients = 2, 16
    knots = np.r_[np.zeros(degree+1),
                  np.linspace(0., duration, coefficients-degree+1)[1:-1],
                  np.full(degree+1, duration)]
    t = (np.arange(segments)+.5) * duration / segments
    return t, BSpline.design_matrix(t, knots, degree).toarray(), knots


def operators(config):
    """Units are rad/us after applying the explicitly selected frequency factor."""
    b = np.diag(np.sqrt([1., 2.]), 1).astype(complex)
    occupation = np.arange(3)
    diagonal = (-config.chi_mhz * np.arange(5)[:, None] * occupation[None, :]
                - config.xi_mhz * occupation[None, :] * (occupation[None, :]-1))
    h0 = np.array([np.diag(x) for x in diagonal]) * config.frequency_factor
    return h0, b+b.conj().T, 1j*(b-b.conj().T)


def make_propagator(config):
    """Midpoint exponentials, chronological scan; no projection until the end."""
    _, basis, _ = spline_basis(config.segments, config.duration_us)
    basis = jnp.asarray(basis)
    h0, hx, hy = map(jnp.asarray, operators(config))
    dt = config.duration_us / config.segments
    if config.exponential not in ('pade', 'spectral'):
        raise ValueError('exponential must be pade or spectral')
    def propagate(theta):
        iq = basis @ theta.reshape(2, 16).T
        def step(u, pulse):
            h = h0 + pulse[0]*hx + pulse[1]*hy
            change = (jax.vmap(hermitian_step)(dt*h) if config.exponential == 'spectral'
                      else jax.vmap(expm)(-1j*dt*h))
            return change @ u, None
        initial = jnp.broadcast_to(jnp.eye(3, dtype=jnp.complex128), (5, 3, 3))
        return jax.lax.scan(step, initial, iq)[0]
    return jax.jit(propagate)


def metrics_from_blocks(blocks, alpha, target_photon):
    """Keep ancilla leakage: never renormalize the projected cavity operator."""
    logical = blocks[:, 0, 0]
    target = jnp.exp(1j*alpha*(jnp.arange(5)==target_photon))
    overlap = jnp.abs(jnp.vdot(target, logical))/5
    survival = jnp.mean(jnp.abs(logical)**2)
    return dict(squared_trace_infidelity=1-overlap**2,
                unsquared_trace_infidelity=1-overlap,
                mean_ancilla_leakage=1-survival,
                max_basis_ancilla_leakage=jnp.max(1-jnp.abs(logical)**2))


def initial_guess(alpha, config):
    """Local two selective pi rotations compressed to T, then spline-fitted.

    A=pi/T gives a pi Bloch rotation over T/2 for H=A sigma_x. The second
    drive phase alpha-pi produces the desired ground-state geometric phase.
    This is an explicitly reconstructed guess, not an author pulse file.
    """
    t, basis, _ = spline_basis(max(4096, config.segments), config.duration_us)
    phase = (-config.frequency_factor*config.chi_mhz*config.target_photon*t
             + np.where(t < config.duration_us/2, 0., alpha-np.pi))
    amplitude = np.pi/config.duration_us
    iq = amplitude*np.stack([np.cos(phase), np.sin(phase)], -1)
    return np.linalg.lstsq(basis, iq, rcond=None)[0].T.ravel()


def save_json(path, data):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    temporary.replace(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--angles-pi', type=float, nargs='+', default=[-.5, 0., .5])
    ap.add_argument('--segments', type=int, default=512)
    ap.add_argument('--exponential', choices=['pade', 'spectral'], default='pade')
    ap.add_argument('--iterations', type=int, default=1500)
    ap.add_argument('--target-photon', type=int, choices=range(5), default=1)
    ap.add_argument('--frequency-factor', type=float, default=2*np.pi)
    ap.add_argument('--fidelity', choices=['squared_trace', 'unsquared_trace'], default='squared_trace')
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    config = Config(segments=args.segments, target_photon=args.target_photon,
                    frequency_factor=args.frequency_factor, fidelity=args.fidelity,
                    exponential=args.exponential)
    started = time.perf_counter()
    run = dict(status='running', command=[sys.executable, *sys.argv], config=asdict(config),
               paper='https://arxiv.org/abs/2506.03323v1', paper_reproduced=False,
               scope='original Hamiltonian and label optimization; no neural-network training',
               local_choices=['open uniform clamped spline knots', 'compressed two-rotation guess',
                              'unbounded L-BFGS-B', 'explicit photon numbering and 2pi convention',
                              'midpoint integrator, tolerances and representative angles'],
               selection='final optimizer iterate; no best-of-restarts or test selection',
               versions=dict(python=platform.python_version(), jax=jax.__version__),
               script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    save_json(args.output/'run.json', run)
    propagator = make_propagator(config)
    def loss(theta, alpha):
        return metrics_from_blocks(propagator(theta), alpha, config.target_photon)[config.fidelity+'_infidelity']
    value_grad = jax.jit(jax.value_and_grad(loss))
    records = []
    for index, angle_pi in enumerate(args.angles_pi):
        alpha = angle_pi*np.pi
        theta0 = initial_guess(alpha, config)
        initial = metrics_from_blocks(propagator(theta0), alpha, config.target_photon)
        count = 0
        with (args.output/f'angle-{index}-iterations.jsonl').open('w') as log:
            def objective(theta):
                value, gradient = value_grad(theta, alpha)
                return float(value), np.array(gradient, dtype=float)
            def callback(theta):
                nonlocal count
                count += 1
                if count == 1 or count % 50 == 0:
                    row = dict(angle_pi=angle_pi, iteration=count,
                               loss=float(loss(theta, alpha)), seconds=time.perf_counter()-started)
                    log.write(json.dumps(row)+'\n'); log.flush()
                    print(json.dumps(row), flush=True)
                    np.save(args.output/f'angle-{index}-checkpoint.npy', theta)
            result = minimize(objective, theta0, method='L-BFGS-B', jac=True, callback=callback,
                              options=dict(maxiter=args.iterations, ftol=1e-14, gtol=1e-8, maxls=40))
        evaluations = {}
        blocks = None
        for steps in (args.segments, 2*args.segments, 4*args.segments):
            fine = Config(**{**asdict(config), 'segments': steps})
            blocks = np.asarray(make_propagator(fine)(result.x))
            values = metrics_from_blocks(blocks, alpha, config.target_photon)
            evaluations[str(steps)] = {k: float(v) for k,v in values.items()}
            evaluations[str(steps)]['unitarity_max_error'] = float(np.max(np.abs(
                blocks.conj().transpose(0,2,1) @ blocks - np.eye(3))))
        t, basis, knots = spline_basis(4*args.segments, config.duration_us)
        np.savez_compressed(args.output/f'angle-{index}.npz', alpha=alpha, theta=result.x,
                            initial_theta=theta0, time_us=t, iq=basis@result.x.reshape(2,16).T,
                            knots_us=knots, final_blocks=blocks)
        row = dict(angle_pi=angle_pi, initial={k:float(v) for k,v in initial.items()},
                   optimized=evaluations, optimizer_success=bool(result.success),
                   optimizer_message=str(result.message), iterations=int(result.nit),
                   function_evaluations=int(result.nfev), gradient_inf_norm=float(np.max(abs(result.jac))))
        records.append(row)
        save_json(args.output/'metrics.json', dict(records=records, paper_reproduced=False))
        print(json.dumps(row), flush=True)
    run.update(status='passed', wall_seconds=time.perf_counter()-started,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024))
    save_json(args.output/'run.json', run)


if __name__ == '__main__':
    main()
