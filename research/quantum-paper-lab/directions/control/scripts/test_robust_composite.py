"""Independent ODE, physical invariants, and optimization derivatives."""
import numpy as np
from scipy.integrate import solve_ivp

from robust_composite import coefficients, gradient, objective


def test_zero_drive_resonant_rotation_and_subdivision():
    d = np.array([-.8, 0., 1.1])
    np.testing.assert_allclose(coefficients(np.zeros(6), d), np.tile([1, 0, 0, 0], (3, 1)), atol=1e-14)
    np.testing.assert_allclose(coefficients([.25, 0.], np.array([0.])), [[2**-.5, 2**-.5, 0, 0]], atol=1e-14)
    np.testing.assert_allclose(coefficients([.7, .4], d), coefficients([.7]*5+[.4]*5, d), atol=1e-14)


def test_composite_against_piecewise_interaction_frame_ode():
    x = np.array([.6, 1.3, .2, .5, -1.2, .1])
    sx = np.array([[0, 1], [1, 0]])
    sy = np.array([[0, -1j], [1j, 0]])
    sz = np.diag([1, -1])
    for d in (-.8, 0., 1.1):
        u = np.eye(2, dtype=complex)
        edges = np.linspace(-np.pi, np.pi, 4)
        for k in range(3):
            def rhs(t, y):
                omega = x[k]*np.exp(1j*(x[3+k]+d*t))
                return (-.5j*(omega.real*sx+omega.imag*sy)@y.reshape(2, 2)).ravel()
            u = solve_ivp(rhs, edges[k:k+2], u.ravel(), rtol=1e-11, atol=1e-13).y[:, -1].reshape(2, 2)
        c = coefficients(x, np.array([d]))[0]
        actual = c[0]*np.eye(2)-1j*(c[1]*sx+c[2]*sy+c[3]*sz)
        np.testing.assert_allclose(actual, u, atol=1e-10, rtol=0.)


def test_complex_step_gradient_against_real_finite_differences():
    d = np.linspace(-.8, 1.1, 11)
    for x in (np.zeros(6), np.array([.2, .7, 1.3, .1, -1.3, .7])):
        h = 1e-6*np.eye(len(x))
        numeric = (objective(x+h, d)-objective(x-h, d))/(2e-6)
        np.testing.assert_allclose(gradient(x, d), numeric, atol=1e-8, rtol=1e-6)
