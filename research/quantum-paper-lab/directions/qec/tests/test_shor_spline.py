import math
import sys
import unittest
from pathlib import Path

DIRECTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DIRECTION / "scripts"))

from shor_spline import (STARTS, RULES, analyze, catmull, knot, limited_scale,
                         quantize, sample_segment, match)
from cat_capacity import single_rate


class ShorSplineTests(unittest.TestCase):
    def test_control_knot_uses_yield_model_and_shared_step(self):
        item = knot(3, STARTS[3])
        self.assertAlmostEqual(item[2], 0.8099)
        self.assertAlmostEqual(item[3], single_rate(3, item[2]))
        self.assertEqual(item[:2], (678, 1806))

    def test_limiter_is_uniform_and_bounded(self):
        a, b, c, d = (0, 0), (10, 10), (20, 10), (1000, 0)
        scale = limited_scale(a, b, c, d)
        self.assertGreaterEqual(scale, 0)
        self.assertLessEqual(scale, 0.5)
        self.assertAlmostEqual(scale, 1.5 * 10 / max(math.dist(a, c), math.dist(b, d)), places=6)

    def test_four_quantization_rules_are_distinct_and_deterministic(self):
        self.assertEqual(set(RULES), {"ordinary_python_round", "limited_python_round",
                                     "limited_half_down", "limited_1_32_half_down"})
        self.assertEqual(quantize(1302.515625, "limited_1_32_half_down"), 1302)
        self.assertEqual(quantize(2.5, "limited_half_down"), 2)
        self.assertEqual(quantize(2.5, "ordinary_python_round"), 2)

    def test_tangent_and_order(self):
        self.assertEqual(catmull((0, 0), (1, 1), (2, 2), (3, 3), .25), (1.25, 1.25))
        self.assertEqual(limited_scale((0,0,1), (1,1,5), (2,2,1000), (3,3,9)), .5)
        data = [(1, (0,0)), (2, (1,1)), (3,(3,3))]
        self.assertEqual(len(match([(3,3),(0,0),(1,1)],data,0)), 2)
        self.assertEqual(len(match([(0,0),(0,0)],data,0)), 1)

    def test_sample_has_common_parameter_grid(self):
        pts = sample_segment((0, 0), (1, 1), (2, 1), (3, 0), "limited_half_down")
        self.assertEqual(len(pts), 256)
        self.assertEqual(pts[0][0], 1)
        self.assertEqual(pts[-1][0], 256)

    def test_all_later_vertices_are_counted_once_per_rule(self):
        result = analyze()
        self.assertEqual(result["later_targets"], {1: 84, 3: 98, 5: 101, 7: 98})
        self.assertEqual(sum(result["later_targets"].values()), 381)
        self.assertEqual(set(result["rules"]), set(RULES))
        self.assertEqual(result["baseline_prior_figure_tally"],
                         {"passed": 609, "total": 832, "changed": False})
        def tally(key):
            return [sum(v[key] for v in result["rules"][r].values()) for r in RULES]
        self.assertEqual(tally("exact"), [320, 369, 380, 381])
        self.assertEqual(tally("within_half_width"), [336, 381, 381, 381])
        for counts in result["rules"].values():
            self.assertEqual(sum(v["total"] for v in counts.values()), 381)


if __name__ == "__main__":
    unittest.main()
