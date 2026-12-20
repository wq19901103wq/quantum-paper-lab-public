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
        self.assertAlmostEqual(gp.diamond_distance(gp.unitary_kraus(th, "z")), math.sin(th / 2.0), places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = gp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["physical_rzc_passed"])
            self.assertFalse(res["table_vi_passed"])
            self.assertFalse(res["paper_reproduced"])
            self.assertIsNone(res["independent_pseudo_thresholds"])
            pol = res["physical_channels"]["Pol_pi8_C"]
            self.assertAlmostEqual(pol["chi_xy"], 0.02 / math.sqrt(2))
            self.assertAlmostEqual(pol["diamond_dist"], 0.02)
            self.assertAlmostEqual(res["physical_channels"]["ADC"]["diamond_dist"], 0.02)


if __name__ == "__main__":
    unittest.main()
