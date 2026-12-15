"""共同标尺约束、解析界与确定性输出。"""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import bk_scale as bk


class ScaleTests(unittest.TestCase):
    def test_elimination(self):
        self.assertEqual(bk.feasible([(1, 2)], [(0, 5)]), (0, 3+bk.EPS))
        self.assertIsNone(bk.feasible([(0, 3)], [(0, 2)]))
        self.assertIsNone(bk.feasible([(1, 2), (0, 0)], [(0, 1)]))

    def test_interval_contains_surface(self):
        for s in (0, bk.S):
            for xl, xh, pl, ph in ((-.1, .2, -.1, .1),
                                     (-1.5, -.9, 1.2, 1.7),
                                     (.7, 1.1, -2, -1)):
                lo, hi = bk.w_bounds(xl, xh, pl, ph, s)
                for i in range(11):
                    for j in range(11):
                        w = bk.wigner(xl+(xh-xl)*i/10, pl+(ph-pl)*j/10, s)
                        self.assertLessEqual(lo, w)
                        self.assertGreaterEqual(hi, w)

    def test_center_normalization(self):
        self.assertAlmostEqual(bk.wigner(0, 0, 0), -2/math.pi, places=14)
        b = 1+2*bk.S
        closed = 2*(math.exp(-4.5/b)-math.exp(-9*bk.S/b))/(math.pi*b*(1-math.exp(-4.5)))
        self.assertAlmostEqual(bk.wigner(0, 0, bk.S), closed, places=14)

    def test_results_and_serialization(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"metrics.json"
            first = bk.run(path)
            before = path.read_bytes()
            second = bk.run(path)
            self.assertEqual(first, second)
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(json.loads(before), json.loads(json.dumps(first)))
            self.assertNotIn(b"\r", before)
            self.assertTrue(path.with_name("comparison.csv").exists())
            self.assertFalse(path.with_name("run.json").exists())
            self.assertEqual(first["verdict"], "excluded")
            self.assertLess(first["necessary_k_interval"][1], 1202)
            self.assertEqual(first["reverse_valley"]["possible_boxes"], 0)
            self.assertGreater(first["reverse_valley"]["gap_px"], 29)
            self.assertEqual(len(first["reference_rows"]), 2884)


if __name__ == "__main__":
    unittest.main()
