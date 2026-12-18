import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import broadband_scaling as scaling


class ScalingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = scaling.compare()

    def test_linewidth_and_conversion_direction(self):
        cases = self.results["cases"]
        total = cases["measured_total"]["total_fwhm_mhz"]
        external = cases["output_only"]
        self.assertAlmostEqual(external["output_fwhm_mhz"], total)
        self.assertGreater(external["total_fwhm_mhz"], total)
        points = {row["group"]: row["value"] for row in self.results["rows"]
                  if row["metric"] == "omega"}
        self.assertAlmostEqual(points["output_only"], scaling.BETA * points["measured_total"])
        self.assertAlmostEqual(points["wrong_inverse"], points["measured_total"] / scaling.BETA)
        self.assertLess(points["wrong_inverse"], self.results["joint_omega"][0])

    def test_airy_fwhm_and_joint_endpoints(self):
        s = scaling
        width = self.results["cases"]["airy_pole"]["total_fwhm_mhz"]
        r = math.exp(-math.pi * width / s.FSR)
        phase = math.pi / s.FINESSE
        power = (1-r)**2 / abs(1-r*complex(math.cos(phase), math.sin(phase)))**2
        self.assertAlmostEqual(power, .5, places=12)
        self.assertLess(2*s.SIDEBAND/width, self.results["joint_omega"][0])
        for w in self.results["joint_omega"]:
            v = 2*(s.quiet(s.PUMP, w, s.BETA) + (1-s.ETA2)/s.ETA2)
            for i, value in enumerate((w, v, v, 1/(1+v/2))):
                self.assertLessEqual(abs(value-s.TARGETS[i]), s.TOLERANCES[i]+1e-14)

    def test_noise_and_archived_targets(self):
        for omega in (0, 0.56, 10):
            self.assertAlmostEqual(scaling.quiet(0, omega, 0.9), 1)
            self.assertAlmostEqual(scaling.quiet(0.77, omega, 0.9),
                                   1 - 4 * 0.77 * 0.9 / (1.77**2 + omega**2))
        rows = self.results["rows"]
        for metric, count, passed in (("curve", 974, 974), ("classical", 75, 75),
                                       ("peak", 10, 10), ("bandwidth", 10, 1)):
            selected = [row for row in rows if row["metric"] == metric]
            self.assertEqual((len(selected), sum(row["passed"] for row in selected)), (count, passed))
        for case, passed in (("measured_total", 0), ("output_only", 0), ("wrong_inverse", 1),
                             ("output_only_pump_external", 0), ("printed", 4)):
            self.assertEqual(sum(row["passed"] for row in rows if row["group"] == case), passed)


if __name__ == "__main__":
    unittest.main()
