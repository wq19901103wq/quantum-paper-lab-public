import json
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import thermal_ion_gate as ion


class ThermalGate(unittest.TestCase):
    def test_four_spin_basis_direct(self):
        # No spin reduction, periodic reuse or rotating-away of the oscillator.
        n = 5
        a = np.diag(np.sqrt(np.arange(1, n)), 1)
        plus = np.array([[0., 0.], [1., 0.]])
        raise_spin = np.kron(plus, np.eye(2)) + np.kron(np.eye(2), plus)
        kinetic = np.diag(np.tile(np.arange(n), 4))
        times = np.array([0., 2.3, 7., 11.8, 20.])
        psi = np.eye(4*n, dtype=complex)[:, :n]
        for lin, mean, delta, eta, omega in [(True,2,.95,.1,.177), (False,5,.9,.2,.02)]:
            z = 1j*eta*(a+a.T)
            v = np.kron(raise_spin, np.eye(n)+z if lin else expm(z))
            h = omega*(v+v.conj().T)

            def rhs(t, state):
                return (-1j*(kinetic+np.cos(t*delta)*h)@state.reshape(4*n,n)).ravel()

            sol = solve_ivp(rhs, (0,20), psi.ravel(), t_eval=times, method='DOP853',
                            rtol=1e-11, atol=1e-13)
            self.assertTrue(sol.success)
            g, _, _, e = sol.y.reshape(4,n,n,-1)
            p = (mean/(1+mean))**np.arange(n)/(1+mean)
            trace = p @ (np.sum(abs(g+1j*e)**2, axis=0)/2)
            np.testing.assert_allclose(ion.propagate(times, n, lin)[0], trace, atol=1e-10, rtol=0)

    def test_two_ion_modes(self):
        r = 1/np.sqrt(3)
        np.testing.assert_allclose(ion.spectator(2), [2/3, r, 1+r**4, 1+r**3, 0, 0], atol=1e-12)

    def test_line_assignment_and_clipping(self):
        solid, dashed, dots = json.loads((ion.BASE/'vertices.json').read_text())['ld']
        self.assertEqual([len(solid), len(dashed), len(dots)], [939, 317, 31])
        self.assertEqual(solid[:3], [[350,300],[356,300],[356,308]])
        for pts, factor in [(dashed,2/1.9), (dots,1.)]:
            px, py = np.array(pts).T
            y = (ion.gate.lamb_dicke_fidelity((px-350)/668*factor)-.5)*2526+300
            self.assertLess(max(abs(y-py)), 1)
        px, py = np.array(dashed).T
        wrong = (ion.gate.lamb_dicke_fidelity((px-350)/668)-.5)*2526+300
        self.assertGreater(max(abs(wrong-py)), 80)

    def test_archived_curves(self):
        m = json.loads((ion.BASE/'metrics.json').read_text())
        for name, curve in m['curves'].items():
            if not name.endswith('_solid'):
                self.assertEqual(curve['within5'], curve['points'])
        for name, key, limit in [('4_solid','linear',.01),('5_solid','full',.005)]:
            self.assertLess(m['curves'][name]['rmse'], limit)
            self.assertLess(m[key]['max_change'], .0001)
        self.assertLess(m['thermal']['upper_bound'], .02)
        self.assertLess(m['full']['dashed_tail_rmse'], m['full']['dotted_tail_rmse'])
        self.assertLess(abs(m['full']['peak'][0]-1.9), .1)
        self.assertLess(abs(m['full']['peak'][1]-.92), .01)
