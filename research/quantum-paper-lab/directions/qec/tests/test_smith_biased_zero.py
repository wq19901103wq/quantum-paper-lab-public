import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_biased_zero as scan


class BiasedZeroTests(unittest.TestCase):
    def test_each_root_brackets_zero_and_stays_on_path(self):
        qz = 0.01
        qh = scan.asymptotic.solve_qx(qz)
        for m in (1, 2, 5, 33, 128, 256):
            root = scan.solve_zero(qz, m, qh)
            self.assertGreaterEqual(root, qh)
            self.assertLessEqual(root, 0.5)
            self.assertAlmostEqual(scan.rate(qz, m, root), 0.0, delta=2e-10)
            self.assertGreaterEqual(scan.rate(qz, m, qh), -2e-14)
            self.assertLessEqual(scan.rate(qz, m, 0.5), 2e-14)

    def test_small_finite_scan_selects_maximum_root(self):
        data = scan.calculate((0.01,), 8)
        rows = data["roots"]
        self.assertEqual(len(rows), 8)
        best = max(rows, key=lambda row: (row["zero_rate_qx"], -row["m"]))
        self.assertEqual(data["results"][0]["best_threshold_m"], best["m"])
        self.assertTrue(data["results"][0]["finite_scan_only"])
        self.assertFalse(data["paper_reports_specific_length"])

    def test_requested_budget_and_archived_benchmarks(self):
        self.assertEqual(scan.QZS, (0.01, 0.005))
        self.assertEqual(scan.M_MAX, 256)
        self.assertEqual(scan.BISECTIONS, 45)
        self.assertTrue(math.isfinite(scan.rate(0.01, 6, 0.34)))


if __name__ == "__main__":
    unittest.main()
