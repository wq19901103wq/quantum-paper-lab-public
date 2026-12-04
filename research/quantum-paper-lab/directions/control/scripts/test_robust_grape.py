"""Independent matrix ODE check of rotating-frame endpoints and IQ gradients."""
import math

import numpy as np
import torch
from scipy.integrate import solve_ivp

from robust_grape import grape_propagate


def test_no_drive_and_resonant_rotation():
    torch.set_default_dtype(torch.float64)
    d = torch.linspace(-2., 2., 7)
    c = grape_propagate(torch.zeros(1, 60, 2), d)
    expected = torch.zeros_like(c); expected[..., 0] = 1
    torch.testing.assert_close(c, expected, atol=1e-13, rtol=0.)
    c = grape_propagate(torch.tensor([[[.25, 0.]]]), torch.tensor([0.]))
    torch.testing.assert_close(c, torch.tensor([[[2**-.5, 2**-.5, 0., 0.]]]))


def test_against_independent_lab_frame_ode():
    torch.set_default_dtype(torch.float64)
    iq = np.random.default_rng(7).normal(0, .7, size=(7, 2))
    sx, sy, sz = np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1, -1])
    for delta in (-.8, 0., 1.1):
        u = np.eye(2, dtype=complex)
        edges = np.linspace(-math.pi, math.pi, len(iq)+1)
        for k, (i, q) in enumerate(iq):
            def rhs(t, y):
                omega = (i+1j*q)*np.exp(1j*delta*t)
                return (-.5j*(omega.real*sx+omega.imag*sy)@y.reshape(2, 2)).ravel()
            u = solve_ivp(rhs, edges[k:k+2], u.ravel(), rtol=1e-11, atol=1e-13).y[:, -1].reshape(2, 2)
        c = grape_propagate(torch.tensor(iq[None]), torch.tensor([delta]))[0, 0].numpy()
        actual = c[0]*np.eye(2)-1j*(c[1]*sx+c[2]*sy+c[3]*sz)
        np.testing.assert_allclose(actual, u, rtol=0., atol=1e-10)


def test_iq_gradient_including_zero_drive():
    torch.set_default_dtype(torch.float64)
    torch.set_num_threads(1)
    for iq in (torch.zeros(1, 3, 2), torch.randn(2, 3, 2)*.2):
        iq.requires_grad_(True)
        assert torch.autograd.gradcheck(grape_propagate, (iq, torch.tensor([0., .7])), atol=1e-6, rtol=1e-4)
