import unittest

from scripts.birnbaum_normal import (
    HALF_WIDTH_PDF,
    T_LIMIT,
    X_SCALE,
    Y_SCALE,
    diagnose,
    nearest,
    project,
)


class ProjectionTests(unittest.TestCase):
    def test_projection_to_slanted_segment(self):
        distance, x, fraction = project((1, 1), (0, 0), (2, 0))
        self.assertEqual((distance, x, fraction), (1, 1, 0.5))

    def test_projection_clamps_at_segment_end(self):
        distance, x, fraction = project((3, 1), (0, 0), (2, 0))
        self.assertEqual((distance, x, fraction), (math_sqrt_2(), 2, 1))

    def test_nearest_reports_curve_endpoint_truncation(self):
        distance, x, clipped = nearest((3 * X_SCALE, Y_SCALE), [(0, 0), (2, 0)])
        self.assertTrue(clipped)
        self.assertAlmostEqual(distance, (X_SCALE**2 + Y_SCALE**2) ** 0.5)
        self.assertEqual(x, 2)

    def test_axis_units_and_disconnected_peaks(self):
        self.assertEqual(X_SCALE, 262.2256)
        pts = [{"x": 0.97, "paper": 0, "computed": 1}]
        (row,) = diagnose(pts, [(-1.01, 0), (-1, 0), (1, 0), (1.01, 0)])
        self.assertAlmostEqual(row["distance_pdf"], 0.03 * X_SCALE)
        self.assertTrue(row["endpoint_clipped"])
        self.assertFalse(row["normal_pass"])

    def test_original_vertical_and_normal_limits_are_distinct(self):
        self.assertAlmostEqual(T_LIMIT, 4.17899 / (2 * 5302.13))
        self.assertEqual(HALF_WIDTH_PDF, 4.17899 / 2)


def math_sqrt_2():
    return 2**0.5


if __name__ == "__main__":
    unittest.main()
