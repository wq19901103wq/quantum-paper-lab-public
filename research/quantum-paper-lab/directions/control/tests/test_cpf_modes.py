"""Physical partial-trace tests; standard library only."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('cpf_modes', Path(__file__).resolve().parents[1]/'scripts/cpf_modes.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ModesTests(unittest.TestCase):
    def test_ideal_and_loss_filter(self):
        f = [1., 0.]
        modes = [[-1., 0.], f, [.5, 0.], f]
        block = m.density(modes, [1., 1.])
        survival = sum(block[i][i].real for i in range(4))
        self.assertAlmostEqual(survival, 3.25/4)
        self.assertAlmostEqual(m.fidelity(block)/survival, 3.5**2/13)
        self.assertAlmostEqual(m.fidelity(m.density(modes,[1.,1.],True)),1.)

    def test_direct_overlap_not_input_projection(self):
        # Both outputs orthogonal to f yet mutually coherent.
        modes = [[0.,1.],[1.,0.],[0.,1.],[1.,0.]]
        rho = m.density(modes,[1.,1.])
        self.assertEqual(rho[0][2], .25)
        self.assertEqual(m.inner(modes[1],modes[0],[1.,1.]),0.)
        self.assertAlmostEqual(m.fidelity(rho),.25)

    def test_complex_hermiticity_and_positivity(self):
        modes = [[1j,0.],[1.,0.],[0.,1.],[0.,1j]]
        rho = m.density(modes,[.5,.5])
        self.assertEqual(rho[0][1],.125j)
        for i in range(4):
            for j in range(4):
                self.assertEqual(rho[i][j],rho[j][i].conjugate())
        for vector in ([1,2j,-3,4j],[1,1,1,1],[-1,1,1,1]):
            q=sum(complex(vector[i]).conjugate()*rho[i][j]*vector[j]
                  for i in range(4) for j in range(4))
            self.assertLess(abs(q.imag),1e-12)
            self.assertGreaterEqual(q.real,-1e-12)

    def test_physical_balance_and_convergence(self):
        a=m.solve(.5,120,3,h=.025)
        b=m.solve(.5,120,3,h=.0125)
        self.assertLess(b['residual'],1e-7)
        self.assertAlmostEqual(b['survival'],1-b['Pe'],places=8)
        self.assertAlmostEqual(b['F_unconditional'],b['F_cond']*b['survival'])
        for key in ('F_cond','F_branch','Ps'):
            self.assertLess(abs(a[key]-b[key]),1e-6)
        self.assertAlmostEqual(sum(b['rho_conditional'][i][i] for i in range(4)),1.)
        self.assertLessEqual(b['F_cond'],1.)

    def test_zero_and_grid(self):
        with self.assertRaises(ValueError):
            m.density([[0.]]*4,[1.],True)
        with self.assertRaises(ValueError):
            m.waves(100,3,1,.03)


if __name__ == '__main__':
    unittest.main()
