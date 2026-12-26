import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import sivak_joint_sweep_analysis as joint

RUN = HERE / "results/sivak-joint-sweep-20261225"


class JointSweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = joint.analyze(RUN)

    def test_full_grid(self):
        rows = self.result["slopes"]
        self.assertEqual(len(rows), 5 * 4 * 3)
        self.assertFalse(self.result["paper_reproduced"])
        fixed = [r for r in rows if r["window"] == "fixed" and r["d"] == "all"]
        self.assertEqual([r["n"] for r in fixed], [113, 126, 116, 52, 75])
        self.assertTrue(all(r["distances"] == "3,5,7" for r in fixed))
        self.assertTrue(all(r["within_10pct"] is False for r in fixed))
        np.testing.assert_allclose([r["slope"] for r in fixed],
                                   [3.673931, 3.149258, 2.762004, .835204, .748594], atol=1e-6)

    def test_predictions_and_interpolation(self):
        rows = self.result["predictions"]
        np.testing.assert_allclose([r["prediction"] for r in rows],
                                   [4.840065, 10.545671, 7.202905, 1.179893, .712727], atol=1e-6)
        self.assertAlmostEqual(rows[2]["prediction"], rows[1]["prediction"] * .5**.55)
        self.assertGreater(rows[4]["ratio"], 1.)

    def test_coordinate_specific_references(self):
        for r in self.result["slopes"]:
            if r["d"] == "all":
                eq8 = r["window"] == "eq8"
                ref = {1: 8.66273, 10: 1.99266} if eq8 else {1: 9.23573, 10: 3.21092}
                self.assertAlmostEqual(r["scatter"], ref[r["P"]], places=5)
                self.assertEqual(r["red"] is None, eq8)

    def test_both_tails_and_ineligible_distance(self):
        x = np.ones((5, 2))
        for slope, expected in ((.8, False), (1., True), (1.2, False)):
            rows = joint.compare({3: (x * [1, slope], x), 5: (x[:4], x)},
                                 1, .008, 2, "fixed", 1.)
            self.assertIsNone(rows[1]["slope"])
            self.assertEqual(rows[-1]["distances"], "3")
            self.assertIs(rows[-1]["within_10pct"], expected)
        ev, ref = joint.samples(RUN, 1, 3, "w0.008_f4")
        ref.failures[...] = 24
        self.assertEqual(len(joint.fixed_points(ev, ref, 3)), 0)
