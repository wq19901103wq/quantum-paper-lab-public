"""Check angle conventions and continuous-vs-discretized dynamics independently."""
import math

import torch

from robust_gateset import Gateset, adaptive, loss, propagate, target


def test_rectangular_family_and_loss_identity():
    torch.set_default_dtype(torch.float64)
    theta = torch.linspace(0, math.pi, 11)
    c = propagate(None, theta, torch.zeros_like(theta), 31)
    torch.testing.assert_close(c, target(theta), atol=2e-14, rtol=0.)
    d = propagate(None, theta, torch.linspace(-.4, .4, 11), 128)
    torch.testing.assert_close(loss(d, theta), 2*(1-(d*target(theta)).sum(-1)), atol=1e-13, rtol=0.)


def test_continuous_ode_and_midpoint_converge():
    torch.set_num_threads(1)
    torch.set_default_dtype(torch.float64)
    torch.manual_seed(21)
    model = Gateset()
    theta, delta = torch.tensor([0., .6, math.pi]), torch.tensor([-.4, .1, .4])
    with torch.no_grad():
        exact = adaptive(model, theta, delta)
        coarse = propagate(model, theta, delta, 1024)
        fine = propagate(model, theta, delta, 2048)
    e1, e2 = (coarse-exact).abs().max(), (fine-exact).abs().max()
    assert e2 < e1/3
    assert e2 < 2e-5
    torch.testing.assert_close((exact**2).sum(-1), torch.ones(3), atol=1e-7, rtol=0.)
