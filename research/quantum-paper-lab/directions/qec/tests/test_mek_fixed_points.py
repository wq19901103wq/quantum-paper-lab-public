"""Exact-input and polynomial-interval regressions for the MEK fixed-point repair."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_fixed_points as m


class FixedPointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cols, cls.audit = m.load_rows()

    def test_all_three_csv_columns_are_loaded_row_by_row(self):
        self.assertEqual(len(self.audit), 44)
        self.assertEqual(self.cols["paper_coefficient"], self.cols["fig4_coefficient"])
        self.assertEqual(self.audit[0]["paper"], "1")
        self.assertEqual(self.audit[0]["fig4"], "1")
        self.assertEqual(self.audit[0]["printed_b3"], "1/4")
        self.assertEqual(self.audit[-1]["weight"], 10)

    def test_paper_weight_rows_recover_section_iii_exactly(self):
        from math import comb

        for metric, power in m.PAPER.items():
            expected = [
                sum(
                    power[j] * comb(10 - j, w - j)
                    for j in range(min(w, len(power) - 1) + 1)
                )
                for w in range(11)
            ]
            self.assertEqual(
                self.cols["paper_coefficient"][metric], list(map(m.F, expected))
            )

    def test_zero_root_is_removed_and_threshold_is_unique(self):
        poly = m.fixed_poly(
            self.cols["paper_coefficient"]["first"],
            self.cols["paper_coefficient"]["accept"],
        )
        roots = m.roots_unit(poly)
        self.assertEqual(len(roots), 1)
        self.assertEqual(roots[0][2], 1)
        a, b, _ = roots[0]
        self.assertTrue(m.F(885, 10000) < a / 2 < b / 2 < m.F(895, 10000))
        self.assertEqual([m.sign_at(poly, t / (1 - t)) for t in (a, b)], [-1, 1])
        self.assertAlmostEqual(float((a + b) / 4), 0.0891682611559064)
        self.assertEqual(poly[0], 0)

    def test_printed_acceptance_is_positive_and_endpoints_are_defined(self):
        a = self.cols["printed_b3_coefficient"]["accept"]
        self.assertTrue(all(x >= 0 for x in a))
        self.assertEqual(a[0], m.F(1, 4))
        self.assertGreater(sum(a), 0)

    def test_exact_root_counts_cover_full_open_interval(self):
        c = self.cols["printed_b3_coefficient"]
        for metric in ("first", "second", "either"):
            poly = m.fixed_poly(c[metric], c["accept"])
            intervals = m.roots_unit(poly)
            self.assertEqual(intervals, [])
            self.assertTrue(all(c > 0 for c in poly[1:]))
            self.assertEqual(poly[0], 0)


if __name__ == "__main__":
    unittest.main()
