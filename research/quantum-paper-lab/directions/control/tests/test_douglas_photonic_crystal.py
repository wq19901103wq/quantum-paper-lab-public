import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import douglas_photonic_crystal as dp


class DouglasPhotonicCrystal(unittest.TestCase):
    def test_bound_state_and_resonance(self):
        self.assertAlmostEqual(dp.bound_state_delta(-1.0), 1.0, places=12)
        cp = dp.cavity_params(-1.0)
        self.assertAlmostEqual(cp["Delta_c_beta"], 0.0, places=12)
        self.assertAlmostEqual(cp["P_e"], 0.5, places=12)
        self.assertGreater(dp.cavity_params(-10.0)["L_a"], dp.cavity_params(5.0)["L_a"])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["momentum_space_pole_max_rel_diff"], 0.01)
            self.assertAlmostEqual(res["cooperativity_scaling"][2]["C_L"], 100.0, places=9)


if __name__ == "__main__":
    unittest.main()
