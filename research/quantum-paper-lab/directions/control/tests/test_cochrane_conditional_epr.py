import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cochrane_conditional_epr as co


class CochraneConditionalEPR(unittest.TestCase):
    def test_entanglement_and_phase_sum(self):
        self.assertGreater(co.entropy_photon_subtracted(0.6), co.entropy_tmsv(0.6))
        self.assertAlmostEqual(co.entropy_tmsv(0.0), 0.0, places=12)
        self.assertGreater(co.phase_sum_prob(0.0, 0.9), co.phase_sum_prob(math.pi / 2, 0.9))
        # Riemann sum over [-pi, pi] of the unnormalized joint phase density integrates to 2*pi
        grid = [2 * math.pi * i / 60 - math.pi for i in range(60)]
        integral = sum(co.phase_sum_prob(phi, 0.7) for phi in grid) * (2 * math.pi / 60)
        self.assertAlmostEqual(integral, 2 * math.pi, delta=1e-3)

    def test_coherent_and_number_phase_ordering(self):
        f_std = co.cf_fidelity("gaussian", "coherent", math.atanh(0.8))
        f_ps = co.cf_fidelity("photon_subtracted", "coherent", math.atanh(0.8))
        self.assertLess(abs(f_std - 0.9), 1e-4)
        self.assertLess(abs(f_ps - 0.9246), 1e-4)
        for k in (0, 5):
            fs = co.number_phase_fidelity(0.75, 3.0, k, "std")
            fps = co.number_phase_fidelity(0.75, 3.0, k, "ps")
            self.assertGreater(fps, fs)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = co.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["local_checks_passed"])
            self.assertAlmostEqual(res["fig9_max_improvement"]["lam"], 0.37, delta=0.005)
            self.assertAlmostEqual(res["fig9_relative_maximum"]["lam"], 0.3222, delta=1e-4)


if __name__ == "__main__":
    unittest.main()
