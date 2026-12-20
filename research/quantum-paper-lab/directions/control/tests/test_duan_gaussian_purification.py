import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_gaussian_purification as dp


class DuanGaussianPurification(unittest.TestCase):
    def test_combinatorial_weights_and_normalization(self):
        self.assertEqual(dp.f_j(0, 4), 1)
        self.assertEqual(dp.f_j(2, 3), 6)
        self.assertEqual(dp.f_j(3, 2), 4)
        j, fj, pj, ent = dp.outcome_dist(math.tanh(1.0), 4)
        self.assertAlmostEqual(float(pj.sum()), 1.0, places=10)
        self.assertAlmostEqual(ent[6], math.log2(84), places=12)

    def test_loss_suppression(self):
        lam = math.tanh(1.0)
        _, _, p0, ent = dp.outcome_dist(lam, 4, 0.0)
        _, _, p1, _ = dp.outcome_dist(lam, 4, 0.04)
        self.assertLess(float(p1.sum()), float(p0.sum()))
        self.assertAlmostEqual(float(p1[3] / p1[0]), float(p0[3] / p0[0]) * math.exp(-0.12), places=10)

    def test_vacuum_and_loss_at_fixed_j(self):
        self.assertEqual(dp.tmsv_entropy(0), 0.)
        j, _, p0, e0 = dp.outcome_dist(0.5, 3)
        _, _, p1, e1 = dp.outcome_dist(0.5, 3, .04)
        self.assertEqual(e0[2], e1[2])
        self.assertLess(float(p1 @ e1 / p1.sum()), float(p0 @ e0))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            w = res["qnd_measurement_window"]
            self.assertLess(w["T_min_ns"], w["T_example_ns"])
            self.assertLess(w["T_example_ns"], w["T_max_ns"])


if __name__ == "__main__":
    unittest.main()
