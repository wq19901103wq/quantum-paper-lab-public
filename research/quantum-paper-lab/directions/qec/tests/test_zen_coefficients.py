import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_coefficients as zc


class ZenCoefficientsTests(unittest.TestCase):
    def test_degenerate_hulls_and_intersection(self):
        box = ((1, 2), (1, 2))
        self.assertFalse(zc._intersects_box([(0, 0)], box))
        self.assertFalse(zc._intersects_box([(0, 0), (0.5, 0.5)], box))
        self.assertTrue(zc._intersects_box([(0, 0), (3, 3)], box))

    def test_fit_and_circuit_scope(self):
        result = zc.run()
        self.assertFalse(result["circuit_identity"]["same"])
        self.assertEqual(len(result["results"]), 73)
        self.assertEqual(
            result["strict_low_noise"]["flag_matches_2.98_rounding_count"], 0
        )
        self.assertEqual(
            result["strict_low_noise"]["msmt_matches_15.1_rounding_count"], 0
        )

    def test_common_weight_hull_excludes_rounding_rectangle(self):
        result = zc.run()["common_nonnegative_weights"]
        self.assertEqual(len(result["p_grid"]), 20)
        self.assertEqual(len(result["class_domains"]), 73)
        self.assertTrue(
            all(
                len(v["vertices"]) > 2 and not v["intersects"]
                for v in result["class_domains"]
            )
        )
        self.assertAlmostEqual(result["all_p_msmt_max"], 13.664582803795085)
        self.assertFalse(result["intersects_target_box"])
        self.assertLess(
            max(p[1] for p in result["hull_vertices"]), result["target_box"][1][0]
        )


if __name__ == "__main__":
    unittest.main()
