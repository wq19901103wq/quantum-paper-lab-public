"""原图坐标、比较口径及正文结论的回归测试。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import domains


class DrawingTests(unittest.TestCase):
    def test_vertical_segment_and_endpoints(self):
        model = np.array([[3., 1.], [3., 3.], [3., 5.]])
        d, foot, idx = domains.project(np.array([[4., 2.5], [3., 0.], [3., 7.]]), model)
        np.testing.assert_allclose(d, [1, 1, 2])
        np.testing.assert_allclose(foot, [[3, 2.5], [3, 1], [3, 5]])
        np.testing.assert_allclose(idx, [.75, 0, 2])

    def test_eps_reverse_and_join(self):
        block = "gs 898 388 5357 4225 MR c np\n"
        block += "1 1 3 3 2 MP stroke\n2 2 1 1 2 MP stroke\n"
        block += "1 1 5 6 2 MP stroke\n" * 3
        curves = domains.eps_curves(block + "DA\n1 1 7 7 2 MP stroke")
        np.testing.assert_array_equal(curves[0], [[1, 1], [3, 3], [4, 4]])

    def test_strokes_ignore_tick_and_rejoin_singleton(self):
        ink = np.zeros((1189, 1846), bool)
        ink[682:686] = True
        ink[657:664, 714] = True  # Tick joined to upper frame of Fig. 5b
        ink[938:946, 200] = True
        ink[947, 200] = True
        rows = list(domains.raster_points(ink, "5b"))
        self.assertIn(("5b", 1, 200, 942.5, 0), rows)
        for i in (0, 1):
            self.assertIn(("5b", i, 714, 683.5, 1), rows)
        ink[800, 200] = True
        with self.assertRaises(ValueError):
            list(domains.raster_points(ink, "5b"))


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = domains.references(None, None, None)
        cls.errors, cls.curves, _, _ = domains.compare_curves(cls.groups, 4001)
        cls.checks = domains.landmarks()

    def test_archived_points(self):
        for i in (0, 1):
            branch = self.groups["5b", i]
            np.testing.assert_array_equal(branch[branch[:, 0] == 714], [[714, 683.5, 1]])
        self.assertIn([200., 942.5, 0.], self.groups["5b", 1].tolist())

    def test_full_comparison(self):
        report = domains.evaluate(self.errors, self.curves, self.checks)
        self.assertTrue(report["paper_reproduced"])
        self.assertEqual(len(self.curves), 44)
        self.assertEqual([v["within"] for v in report["figures"].values()],
                         [1600, 8000, 880, 1704, 648])
        self.assertEqual(sum(v["clipped"] for v in self.curves.values()), 54)
        self.assertEqual(report["raster_shared_columns"], 126)
        self.assertEqual(report["raster_centers"], 522)

    def test_all_targets_required(self):
        curves = dict(self.curves)
        curves["5b.1"] = dict(curves["5b.1"], within=80)
        for args in [(self.errors, curves, self.checks),
                     (dict(self.errors, B=2e-10), self.curves, self.checks),
                     (self.errors, self.curves, dict(self.checks, passed=False))]:
            self.assertFalse(domains.evaluate(*args)["paper_reproduced"])

    def test_chsh_crossing_and_efficiency_limit(self):
        self.assertAlmostEqual(self.checks["F_cross"], .65691408635, places=10)
        self.assertLess(self.checks["F_cross"], 2/3)
        self.assertGreater(self.checks["examples"][0]["B"], 2.)
        gaps = [v["eta"] - 2/3 for v in self.checks["small_r_threshold"]]
        self.assertTrue(0 < gaps[2] < gaps[1] < gaps[0] < 1e-4)


if __name__ == "__main__":
    unittest.main()
