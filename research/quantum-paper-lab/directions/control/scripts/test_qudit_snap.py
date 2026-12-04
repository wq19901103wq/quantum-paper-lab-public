"""Numerical checks against independent full-space propagation and differences."""
import unittest
import jax
import numpy as np
from scipy.linalg import block_diag, expm, expm_frechet

from qudit_snap import Config, hermitian_step, initial_guess, make_propagator, metrics_from_blocks, operators, spline_basis


class QuditSnapTests(unittest.TestCase):
    def test_spectral_derivative_including_degenerate_levels(self):
        rng = np.random.default_rng(92)
        raw = rng.normal(size=(3,3))+1j*rng.normal(size=(3,3))
        direction = (raw+raw.conj().T)/2
        for matrix in (np.zeros((3,3)), np.diag([0., 0., 2.]), direction):
            value, derivative = jax.jvp(hermitian_step, (matrix.astype(complex),), (direction,))
            expected, differential = expm_frechet(-1j*matrix, -1j*direction)
            np.testing.assert_allclose(value, expected, atol=2e-12)
            np.testing.assert_allclose(derivative, differential, atol=2e-12)

    def test_spectral_propagation_and_gradient_match_pade(self):
        pade = make_propagator(Config(segments=64))
        spectral = make_propagator(Config(segments=64, exponential='spectral'))
        def loss(propagate, theta):
            return metrics_from_blocks(propagate(theta), .7, 1)['squared_trace_infidelity']
        for theta in (np.zeros(32), initial_guess(.7, Config())):
            np.testing.assert_allclose(spectral(theta), pade(theta), atol=5e-12)
            expected = jax.grad(lambda t: loss(pade, t))(theta)
            actual = jax.grad(lambda t: loss(spectral, t))(theta)
            np.testing.assert_allclose(actual, expected, atol=2e-11, rtol=2e-9)

    def test_block_model_matches_full_hilbert_space(self):
        config = Config(segments=16)
        theta = initial_guess(.7, config)
        _, basis, _ = spline_basis(config.segments, config.duration_us)
        h0, hx, hy = operators(config)
        u = np.eye(15, dtype=complex)
        for i, q in basis@theta.reshape(2,16).T:
            h = block_diag(*[x+i*hx+q*hy for x in h0])
            u = expm(-1j*config.duration_us/config.segments*h) @ u
        blocks = np.asarray(make_propagator(config)(theta))
        np.testing.assert_allclose(block_diag(*blocks), u, atol=2e-11, rtol=2e-11)

    def test_gradient_and_leakage_convention(self):
        config = Config(segments=32)
        theta = initial_guess(.7, config)
        propagate = make_propagator(config)
        def loss(t):
            return metrics_from_blocks(propagate(t), .7, 1)['squared_trace_infidelity']
        gradient = np.asarray(jax.grad(loss)(theta))
        for k in (0, 5, 17, 29):
            delta = np.zeros(32); delta[k] = 1e-4
            finite = float(loss(theta+delta)-loss(theta-delta))/2e-4
            self.assertAlmostEqual(gradient[k], finite, delta=2e-7)
        identity = np.broadcast_to(np.eye(3, dtype=complex), (5,3,3)).copy()
        self.assertAlmostEqual(float(metrics_from_blocks(identity, 0, 1)['squared_trace_infidelity']),0.)
        identity[:,0,0] = .5
        values = metrics_from_blocks(identity, 0, 1)
        self.assertAlmostEqual(float(values['squared_trace_infidelity']),.75)
        self.assertAlmostEqual(float(values['mean_ancilla_leakage']),.75)


if __name__ == '__main__':
    unittest.main()
