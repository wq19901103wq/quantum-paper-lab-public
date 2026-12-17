import unittest

from scripts.fujii_parity import pass_intervals


class FujiiParityTests(unittest.TestCase):
    def test_zero_weight_can_pass_centered_point(self):
        intervals = pass_intervals([1.0] * 20, [0.0] * 20, 1.0, 0.0, 0.005)
        self.assertEqual(len(intervals), 1)
        self.assertLessEqual(intervals[0][0], 1e-10)
        self.assertGreaterEqual(intervals[0][1], 1.0 - 1e-10)

    def test_weight_interval_respects_noise_and_tolerance(self):
        # This point's mean starts 0.2 above target, and w removes a unit
        # zero-delay term. The accepted interval must contain the exact center.
        ys = [1.2] * 20
        zs = [1.0] * 20
        intervals = pass_intervals(ys, zs, 1.0, 0.0, 0.005)
        self.assertTrue(any(lo <= 0.2 <= hi for lo, hi in intervals))

    def test_narrow_and_singleton(self):
        for allowance in (1e-6, 0):
            result = pass_intervals([0.12345] * 20, [1.0] * 20, 0.0, 0.0, allowance)
            self.assertEqual(len(result), 1)
            self.assertAlmostEqual(result[0][0], 0.12345 - allowance)
            self.assertAlmostEqual(result[0][1], 0.12345 + allowance)

    def test_unreachable_point_has_empty_interval(self):
        self.assertEqual(pass_intervals([2.0] * 20, [0.0] * 20, 1.0, 0.0, 0.005), [])


if __name__ == "__main__":
    unittest.main()
