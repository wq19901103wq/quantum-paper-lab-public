import math
import unittest

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_css_region as region


class CSSRegionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.xs, cls.boundaries = region.solve()

    def test_closed_form_matches_one_iteration_and_disk_clip(self):
        for i in range(101):
            b = region.XC + (self.xs[-1] - region.XC) * i / 100
            if i == 0:  # exact unstable axis root; handled analytically
                continue
            a = region.boundary_a(b, 1)
            self.assertAlmostEqual(a, region.closed_form_a(b), delta=1e-12)
            self.assertLessEqual(a * a + b * b, 1 + 1e-12)

    def test_endpoints_and_boundary_sides(self):
        data = self.data
        rows = data["endpoint_and_boundary_checks"]["rows"]
        self.assertEqual(len(rows), 10)
        self.assertTrue(
            data["endpoint_and_boundary_checks"][
                "all_unsaturated_threshold_residuals_within_2e-9"
            ]
        )
        for row in rows:
            self.assertLessEqual(row["a_boundary"] ** 2 + row["b"] ** 2, 1 + 1e-12)
            if row["threshold_residual_applicable"]:
                self.assertLessEqual(abs(row["boundary_residual"]), 2e-9)
        self.assertTrue(data["metrics"]["n1_closed_form_passed"])
        for n in region.DEPTHS:
            for i in range(1, 1000, 10):
                a, b = self.boundaries[n][i], self.xs[i]
                if a + 1e-7 < math.sqrt(1 - b * b):
                    self.assertGreater(region.iter_b(a - 1e-7, b, n), region.XC)
                    self.assertLess(region.iter_b(a + 1e-7, b, n), region.XC)

    def test_full_grid_comparisons_are_finite_and_connected_diagnostic(self):
        data, xs, boundaries = self.data, self.xs, self.boundaries
        self.assertEqual(len(xs), 1001)
        self.assertAlmostEqual(xs[0], region.XC, delta=2e-16)
        self.assertAlmostEqual(xs[-1], 0.92733387158, delta=1e-11)
        self.assertTrue(
            data["connectedness_diagnostic"][
                "a_threshold_monotone_on_65_point_spot_grids"
            ]
        )
        for n in region.DEPTHS:
            self.assertEqual(len(boundaries[n]), len(xs))
            self.assertTrue(all(math.isfinite(a) and a >= 0 for a in boundaries[n]))
        for stats in data["metrics"]["by_level"].values():
            self.assertGreaterEqual(stats["max_abs_width_difference"], 0)
            self.assertGreaterEqual(stats["absolute_quadrant_area_difference"], 0)


if __name__ == "__main__":
    unittest.main()
