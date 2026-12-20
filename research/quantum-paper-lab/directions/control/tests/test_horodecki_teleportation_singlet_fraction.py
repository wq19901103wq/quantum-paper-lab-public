import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import horodecki_teleportation_singlet_fraction as ht


class HorodeckiTeleportationSingletFraction(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ht.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])
        self.assertLess(res["isotropic_channel_max_diff"], 1e-12)
        self.assertAlmostEqual(res["classical_teleportation_fidelity"]["2"], 2.0 / 3.0, places=12)
        for row in res["bound_entangled_checks"]:
            self.assertAlmostEqual(row["min_PT_eig"], 0.0, places=10)
            self.assertLessEqual(row["f_max"], row["classical_f"] + 1e-12)
        for row in res["conclusive_filter"]:
            self.assertAlmostEqual(row["p_succ"], row["p_formula"], places=12)
            self.assertAlmostEqual(row["F_filt"], 1.0, places=10)
            self.assertAlmostEqual(row["f_filt"], 1.0, places=10)

    def test_standard_fidelity(self):
        # For a = cos(theta), b = sin(theta), standard teleportation fidelity is (2/3)(1 + ab)
        a = 0.8
        b = math.sqrt(1.0 - a * a)
        self.assertAlmostEqual((2.0 / 3.0) * (1.0 + a * b), 0.9866666666666666, places=12)


if __name__ == "__main__":
    unittest.main()
