import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from shor_nodes import KNOTS, analyze, estimate, zero


class ShorNodesTest(unittest.TestCase):
    def test_secants(self):
        self.assertAlmostEqual(zero(.8, -.01, .82, .01), .81)
        self.assertAlmostEqual(zero(.81, .01, .82, .02), .80)
        for k, (a, b, c) in KNOTS.items():
            for method, p, q in (("positive_secant", b, c), ("signed_secant", a, b),
                                 ("zeroed_endpoint", a, b)):
                mid, lo, hi = estimate(k, p, q, method, .5)
                self.assertLessEqual(lo, mid)
                self.assertLessEqual(mid, hi)
                _, wide_lo, wide_hi = estimate(k, p, q, method, 2.5)
                self.assertLessEqual(wide_lo, lo)
                self.assertLessEqual(hi, wide_hi)

    def test_full_scope_and_missing_inputs(self):
        result = analyze()
        self.assertEqual((result["figure_passed"], result["figure_points"]), (609, 832))
        self.assertEqual((result["table_passed"], result["later_table_passed"]), (9, 14))
        self.assertTrue(result["shared_plot_digest"])
        self.assertIsNone(result["eps"])
        bound = result["common_yield_quantization"]
        self.assertEqual((bound["table_k"], bound["knot_k"]), (6, 7))
        self.assertTrue(bound["excludes_both"])
        self.assertLess(bound["positive_knot_max"], 5.66e-6)
        self.assertGreater(bound["truncation_min"], 1.01e-5)
        self.assertEqual(result["unidentified_knots"], [2, 4, 6, 8, 9, 10, 11, 12, 13, 14])
        rows = result["comparisons"]
        self.assertEqual([r["k"] for r in rows if r["kind"] == "table" and not r["passed"]],
                         [6, 8, 9, 11, 13])
        self.assertEqual(sum(r["kind"] == "knot" for r in rows), 8)
        self.assertTrue(all(math.isfinite(r["local"]) for r in rows))
        for kind, hits in (("positive_secant", [1, 3, 5, 7]), ("signed_secant", [1, 3, 5, 7]),
                           ("zeroed_endpoint", [1, 5])):
            self.assertEqual([r["k"] for r in rows if r["kind"] == kind and r["overlaps"]], hits)
