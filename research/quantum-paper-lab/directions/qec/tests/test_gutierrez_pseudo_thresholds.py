import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import gutierrez_pseudo_thresholds as gp


class GutierrezPseudoThresholds(unittest.TestCase):
    def test_physical_rzc_and_rhc(self):
        th = 0.03
        chi = gp.kraus_to_chi(gp.unitary_kraus(th, "z"))
        self.assertAlmostEqual(chi[0, 0].real, 2.0 - th * th / 2.0, places=6)
        self.assertAlmostEqual(chi[0, 3].imag, math.sin(th), places=12)
        self.assertAlmostEqual(chi[3, 3].real, 0.5 * th * th, places=6)
        self.assertAlmostEqual(gp.diamond_distance(gp.unitary_kraus(th, "z")), th / 2.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = gp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertGreater(res["rzc_distance_vs_fidelity_threshold_ratio"], 4.0)
            self.assertLess(res["rzc_distance_vs_fidelity_threshold_ratio"], 6.0)
            self.assertAlmostEqual(res["pseudo_thresholds"]["RZC"]["ddia_th"], 0.0427960493, places=6)


if __name__ == "__main__":
    unittest.main()
