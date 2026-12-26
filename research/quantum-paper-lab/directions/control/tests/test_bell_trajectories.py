from fractions import Fraction as F
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bell_trajectories as q


class BellTrajectories(unittest.TestCase):
    def test_opposite_rotations(self):
        for w in [*np.eye(4), [.37, .21, .15, .27]]:
            calc, rate = q.circuit(w)
            np.testing.assert_allclose(calc, q.step(w), atol=1e-14, rtol=0)
            self.assertAlmostEqual(rate, (w[0]+w[1])**2+(w[2]+w[3])**2, places=14)
        self.assertLess(q.compare_circuits(), 1e-14)

    def test_zero_and_nonzero_increments(self):
        w = F(3, 4), F(1, 4), F(0), F(0)
        self.assertEqual(q.value(w), q.value(q.step(w)))
        self.assertEqual(q.value(q.step(q.step(w))), F(8, 17))
        for u in q.simplex(16):
            w = tuple(F(i, 16) for i in u)
            if 2*max(w) <= 1:
                self.assertLessEqual(max(q.step(w)), F(1, 2))

    def test_stationary_type(self):
        t = q.stationary()
        self.assertGreater(float(t["delta"]), 5e-7)
        self.assertLess(t["dxx"]*float(t["dyy"]), 0)

    def test_caption_and_held_out_markers(self):
        with tempfile.TemporaryDirectory() as d:
            r = q.run(Path(d)/"metrics.json")
        totals = {k: s["a"]["within"]+s["f"]["within"] for k, s in r["series"].items()}
        self.assertEqual(totals, {"published": 0, "55-42-0-3": 8, "55-42-3-0": 8,
                                  "55-42-1-2": 22, "55-42-2-1": 22})
        self.assertEqual(r["grid"]["flat_f"], 20)
        self.assertEqual(r["grid"]["missed_target"], 0)


if __name__ == "__main__":
    unittest.main()
