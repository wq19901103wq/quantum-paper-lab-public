import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cirac_flux as f


class FluxTests(unittest.TestCase):
    def test_generator_identity(self):
        for mode in f.MODES:
            c, forward, reverse = f.coefficients(.05, mode)
            for a, b, u in ((.3+.2j, -.4+.7j, .8), (1j, 0j, -1.)):
                da, db = f.node(a, b, u, c, forward, reverse)
                loss = -2*(a.conjugate()*da+b.conjugate()*db).real
                self.assertAlmostEqual(loss, f.channel_flux(a, b, u, c, mode), places=14)

    def test_rank_and_phase(self):
        d = -f.coefficients(.05, "printed")[0].imag
        u = .7
        self.assertAlmostEqual((d*u*u)*(4*d)-abs(-2j*d*u)**2, 0., places=15)
        self.assertGreater((d*u*u)*(4*d), 0)
        # Rephasing cannot turn a zero off-diagonal magnitude into a nonzero one.

    def test_full_flux(self):
        for mode in f.MODES:
            y = (complex(.2, .3), -.4j, .3+.1j, -.2+.5j, 0, 0, 0, 0)
            dy = f.rhs(.37, y, .2, .05, mode)
            derivative = 2*sum((a.conjugate()*b).real for a, b in zip(y[:4], dy[:4]))
            self.assertAlmostEqual(derivative+sum(dy[4:7]), 0., places=14)

    def test_ideal_integration(self):
        y, balance = f.integrate(0, 0, "printed", h=.01)
        self.assertLess(abs(y[1]-1), 1e-8)
        self.assertLess(balance, 1e-8)


if __name__ == "__main__":
    unittest.main()
