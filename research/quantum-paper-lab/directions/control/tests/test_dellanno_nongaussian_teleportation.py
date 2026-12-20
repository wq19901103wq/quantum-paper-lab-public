import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import dellanno_nongaussian_teleportation as da


class DellAnnoNonGaussianTeleportation(unittest.TestCase):
    def test_gaussian_limit_and_closed_form(self):
        self.assertAlmostEqual(da.fidelity("gaussian", "coherent", 0.0), 0.5, places=12)
        self.assertAlmostEqual(da.fidelity("gaussian", "coherent", 1.0), 1.0 / (1.0 + math.exp(-2.0)), places=10)
        for r in (0.2, 0.6, 1.1):
            for d in (0.2, math.pi / 4, 1.1):
                self.assertAlmostEqual(da.fidelity("squeezed_bell", "coherent", r, d),
                                       da.fidelity_coherent_analytic(r, d), places=9)

    def test_optimal_angles(self):
        for row in da.check_optimal_angles():
            self.assertLess(abs(row["diff_c"]), 2e-5)
            self.assertLess(abs(row["diff_f"]), 2e-5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = da.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            for v in res["ordering_checks"].values():
                self.assertTrue(v["sub_best"] and v["num_worst"])


if __name__ == "__main__":
    unittest.main()
