import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import asenjo_quasi_1d_green as aq


class AsenjoQuasi1DGreen(unittest.TestCase):
    def test_fano_and_waveguide_modes(self):
        self.assertAlmostEqual(aq.fano_t13(0.3, -1.0, 1.0, 1.0).__abs__() ** 2, aq.fano_t14(0.3, -1.0, 1.0, 1.0), places=12)
        ev = np.linalg.eigvals(aq.waveguide_g(5, 0.5))
        self.assertAlmostEqual(max(2 * z.imag for z in ev), 5.0, places=12)
        self.assertAlmostEqual(aq.pcw_tridiag_eigs(5, 2.0)[0], 1.0 + 2 * np.exp(-2.0) * np.cos(np.pi / 6), places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = aq.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["fano_eq13_eq14_max_diff"], 1e-12)
            self.assertAlmostEqual(res["fig2_half_lambda"]["bright_gamma"], 5.0, places=10)


if __name__ == "__main__":
    unittest.main()
