from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import birnbaum_calibration as cal


class CalibrationTests(unittest.TestCase):
    def test_all_intervals_on_linear_curve(self):
        self.assertEqual(cal.intervals([(0, 0), (2, 2)], 1, 0.25), [[0.75, 1.25]])

    def test_multiple_branches_are_preserved(self):
        got = cal.intervals([(0, 0), (1, 1), (2, 0)], 0.5, 0.1)
        self.assertEqual(len(got), 2)
        self.assertAlmostEqual(got[0][0], 0.4)
        self.assertAlmostEqual(got[1][1], 1.6)

    def test_common_affine_witness_and_impossibility(self):
        pts = [(-1, [[-2.1, -1.9]]), (1, [[1.9, 2.1]])]
        witness = cal.solve(pts, "affine")
        self.assertIsNotNone(witness)
        self.assertGreater(witness["a"], 0)
        for x, branches in pts:
            xp = witness["a"] * x + witness["b"]
            self.assertTrue(any(lo - 1e-10 <= xp <= hi + 1e-10 for lo, hi in branches))
        self.assertIsNone(cal.solve([(-1, [[2, 2.1]]), (1, [[0, 0.1]])], "affine"))

    def test_repeated_horizontal_coordinate(self):
        compatible = [(1, [[0.5, 1.1]]), (1, [[1.0, 2.0]])]
        self.assertIsNotNone(cal.solve(compatible, "affine"))
        self.assertIsNone(cal.solve([(1, [[0.5, 0.9]]), (1, [[1.0, 2.0]])], "affine"))

    def test_full_diagnostic_inputs(self):
        metrics, rows = cal.calculate()
        self.assertEqual(len(rows), 72)
        self.assertEqual(metrics["vertices"], 72)
        self.assertTrue(all(x is None for x in metrics["whole"].values()))
        for peak in metrics["by_peak"].values():
            self.assertIsNone(peak["affine"])
            self.assertIn("conflicting_vertex_indices", peak)
        self.assertEqual(metrics["vertical_tolerance_T"], cal.TOL)


if __name__ == "__main__":
    unittest.main()
