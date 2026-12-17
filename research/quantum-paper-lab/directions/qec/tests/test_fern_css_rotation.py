import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_css_rotation as f


class RotationTests(unittest.TestCase):
    def test_rotation_ptm_and_translation(self):
        m = f.rotation_ptm(0.2)
        self.assertEqual(m[0], [1.0, 0.0, 0.0, 0.0])
        self.assertEqual(m[1], [0.0, 1.0, 0.0, 0.0])
        self.assertAlmostEqual(m[2][2], m[3][3])
        self.assertAlmostEqual(m[2][3], -m[3][2])
        self.assertTrue(all(m[i][0] == 0 for i in range(1, 4)))

    def test_logical_y_is_not_collapsed(self):
        m = f.rotation_ptm(0.383572)
        step = f.apply_level(m)
        self.assertNotEqual(step[2], step[3])
        self.assertNotEqual(step[2], step[1])

    def test_fixed_point_and_damped_channels(self):
        self.assertEqual(f.apply_level(f.rotation_ptm(0)), f.rotation_ptm(0))
        for c, s in [(0.6, 0.3), (-0.5, 0.7), (0.8, 0.0), (0.0, -0.9)]:
            m = f.family(c, s)
            self.assertLess(f.gap(f.encoded_first_layer(m), f.apply_level(m)), 1e-12)
        with self.assertRaises(ValueError):
            f.apply_level([[1.0, 0.0, 0.0, 0.0]] * 4)

    def test_physical_control_and_angle(self):
        d = f.evaluate()
        self.assertFalse(d["paper_reproduced"])
        self.assertTrue(d["first_layer"]["independent_check_passed"])
        for row in d["eq22_perfect_rotation_control"]:
            self.assertLess(max(row["step_errors"]), 1e-12)
            self.assertLess(row["eq22_distance"], 1e-12)
            self.assertLess(row["eq22_encoded_distance"], 1e-12)
        for value in d["boundary_by_depth"].values():
            self.assertAlmostEqual(value, f.PAPER_THETA, delta=5e-7)
        lo, hi = d["bracketing_channels"]
        self.assertLess(f.distance(lo), 1e-12)
        self.assertLess(f.gap(hi, f.family(0, 0)), 1e-12)


if __name__ == "__main__":
    unittest.main()
