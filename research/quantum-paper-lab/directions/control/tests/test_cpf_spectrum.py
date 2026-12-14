"""Run directly with python3 -B <this file>; no third-party dependencies."""
import importlib.util
import math
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'cpf_spectrum.py'
spec = importlib.util.spec_from_file_location('cpf_spectrum', SCRIPT)
cpf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpf)


class SpectrumTests(unittest.TestCase):
    def test_fft_against_direct_transform(self):
        import cmath
        x = [1, 2, -3, .7, 0, 2j, 4, 1]
        for k, actual in enumerate(cpf.fft(x)):
            expected = sum(v * cmath.exp(-2j*math.pi*k*j/len(x))
                           for j, v in enumerate(x))
            self.assertLess(abs(actual - expected), 1e-12)

    def test_truncated_gaussian_dc_and_parseval(self):
        T, padding = 120, 8
        data = cpf.spectrum(T)
        self.assertAlmostEqual(sum(v for _, v in data), 1, places=11)
        # Exact continuous truncated-Gaussian integrals, not an infinite Gaussian.
        width = T/5
        integral = width * math.sqrt(math.pi) * math.erf(2.5)
        norm = width * math.sqrt(math.pi/2) * math.erf(2.5*math.sqrt(2))
        self.assertLess(abs(data[0][1] - integral**2/(norm*padding*T)), 1e-9)

    def test_transfer_conservation_and_empty(self):
        for a in (1, .5):
            for w in (0, .1, 2, 3, 6, 32):
                r, e = cpf.transfer(w, 3, 1, a)
                self.assertAlmostEqual(abs(r)**2 + 2*a*abs(e)**2, 1, places=13)
                empty, e0 = cpf.transfer(w, 0, 1, a)
                self.assertAlmostEqual(abs(empty), 1, places=14)
                self.assertEqual(e0, 0)

    def test_all_cases_and_separate_convergence_controls(self):
        self.assertEqual(len(list(cpf.cases())), 22)
        for args in cpf.cases():
            fine = cpf.solve(*args)
            self.assertLess(abs(fine['energy_residual']), 1e-7)
            self.assertTrue(0 <= fine['F'] <= 1)
            self.assertTrue(0 <= fine['Ps'] <= 1)
            for change in (dict(samples=2048), dict(padding=4), dict(cutoff=16.)):
                other = cpf.solve(*args, **change)
                for key in ('F', 'Ps'):
                    self.assertLess(abs(fine[key]-other[key]), 1e-5, (args, change, key))
            # A further refinement checks the selected final grid as well.
            finer = cpf.solve(*args, samples=8192, padding=8, cutoff=64.)
            for key in ('F', 'Ps'):
                self.assertLess(abs(fine[key]-finer[key]), 1e-5)


if __name__ == '__main__':
    unittest.main()
