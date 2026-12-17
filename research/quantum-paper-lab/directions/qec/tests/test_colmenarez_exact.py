import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import colmenarez_exact as exact


class ExactCountTests(unittest.TestCase):
    def test_integer_range_includes_only_relative_tolerance_counts(self):
        lo, hi = exact.count_range(1.4e-6, 10_000_000)
        self.assertEqual((lo, hi), (14, 14))
        self.assertLessEqual(abs(lo / 10_000_000 - 1.4e-6) / 1.4e-6, 1e-4)

    def test_fisher_exact_matches_small_table_known_value(self):
        p, method = exact.fisher_two_sided_bound(1, 10, 9, 10)
        self.assertAlmostEqual(p, 202 / math.comb(20, 10), places=8)
        self.assertIn("fisher_probability", method)

    def test_oversized_support_returns_valid_conservative_bound(self):
        p, method = exact.fisher_two_sided_bound(50000, 100000, 50000, 100000)
        self.assertEqual(p, 1.0)
        self.assertIn("upper_bound_1", method)

    def test_archive_contains_full_grid_and_target_counts(self):
        metrics, rows = exact.run()
        self.assertEqual(len(rows), 362)
        target = metrics["target_rotated_ME_d11_i5"]
        self.assertEqual(target["local_grid_errors"], 27)
        self.assertEqual(target["followup_errors"], 150)
        self.assertEqual(target["pooled_errors"], 177)
        self.assertEqual(target["pooled_shots"], 60_000_000)
        self.assertEqual(
            len(metrics["selection_strata"]["residual_selected_followups"]), 4
        )


if __name__ == "__main__":
    unittest.main()
