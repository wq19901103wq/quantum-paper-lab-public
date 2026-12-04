"""针对物理传播顺序、Appendix D展开式和反向传播的必要数值比较。"""
import math
import unittest

import numpy as np
import torch
from scipy.integrate import solve_ivp
from robust_gate import Pulse, product, propagate, quantities


class RobustGateTests(unittest.TestCase):
    """用独立矩阵动力学确认SU(2)实现，而不只重复同一公式。"""
    def setUp(self):
        torch.set_num_threads(1)
        torch.set_default_dtype(torch.float64)
        torch.manual_seed(12)

    def test_rectangular_and_continuous_drive(self):
        c = propagate(None, torch.tensor([0.]), 128)[0]
        np.testing.assert_allclose(c.numpy(), [2**-.5,2**-.5,0,0], atol=1e-13)
        model = Pulse()
        sx = np.array([[0,1],[1,0]], complex)
        sy = np.array([[0,-1j],[1j,0]], complex)
        sz = np.diag([1,-1])
        delta = .71
        def rhs(t, flat):
            with torch.no_grad():
                amp, phi = model(torch.tensor([t]))
            omega = amp.item()*np.exp(1j*(phi.item()+delta*t))
            return (-.5j*(omega.real*sx+omega.imag*sy)@flat.reshape(2,2)).ravel()
        u = solve_ivp(rhs, [-math.pi,math.pi], np.eye(2,dtype=complex).ravel(),
                      rtol=1e-11, atol=1e-12).y[:,-1].reshape(2,2)
        with torch.no_grad():
            c = propagate(model, torch.tensor([delta]), 4096)[0].numpy()
        actual = c[0]*np.eye(2)-1j*(c[1]*sx+c[2]*sy+c[3]*sz)
        np.testing.assert_allclose(actual, u, atol=2e-6)

    def test_transfer_by_matrix_product(self):
        c = torch.randn(8,4); c /= c.norm(dim=-1,keepdim=True)
        expected = quantities(c)['max_transfer']
        beta = 2*torch.atan2(c[:,3], c[:,0])
        z = torch.stack((torch.cos(beta/2), torch.zeros_like(beta),
                         torch.zeros_like(beta), -torch.sin(beta/2)), -1)
        result = product(c, product(z,c))
        torch.testing.assert_close((result[:,1:3]**2).sum(-1), expected)

    def test_product_gradient(self):
        a = torch.randn(2,4,requires_grad=True)
        b = torch.randn(2,4,requires_grad=True)
        self.assertTrue(torch.autograd.gradcheck(product, (a,b)))


if __name__ == '__main__':
    unittest.main()
