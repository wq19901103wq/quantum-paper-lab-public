import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_layer as q


class LayerTests(unittest.TestCase):
    def test_equation_52(self):
        x = np.geomspace(.1, 11., 300)
        for r in (q.PRINTED, 1., .6):
            direct = [q.fig4_curve(t, "fixed", s=math.exp(-2*r)) for t in x]
            np.testing.assert_allclose(np.exp(q.fixed(np.log(x), (*q.IDENTITY, r))),
                                       direct, rtol=1e-13)
            for root in ("low", "high"):
                t = q.bandwidth(r)[root]
                self.assertAlmostEqual(t*q.fig4_curve(t, "fixed", s=math.exp(-2*r)), 1.)

    def test_layer_inverse(self):
        u = np.linspace(-.75, 2., 117)
        p = [.015, .99, -.07, 1.01, 1.03]
        answer = q.fit(u, q.fixed(u, p))
        np.testing.assert_allclose(answer, p, atol=1e-9)

    def test_bounds_and_scope(self):
        d, rows = q.analyze()
        self.assertEqual(len(rows), 8*117)
        self.assertFalse(d["paper_reproduced"])
        self.assertLess(d["comparisons"]["printed_none"]["max_gwinc_relative"], 1e-10)
        self.assertFalse(d["vertical_bounds"]["printed"]["possible"])
        lo, hi = d["vertical_bounds"]["R1"]["lower"][0], d["vertical_bounds"]["R1"]["upper"][0]
        self.assertTrue(lo < d["comparisons"]["R1_y"]["parameters"][3] < hi)
        self.assertEqual(d["comparisons"]["R1_y"]["remaining"]["passed"], 112)
        self.assertEqual(d["comparisons"]["printed_none"]["all"]["passed"], 16)
        self.assertEqual(sum(v["original"]["passed"] for v in d["control_curves"].values()), 197)
        for k in range(4):
            self.assertAlmostEqual(d["inferred"][f"stride_{k}"]["parameters"][4], 1., places=4)
