from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import birnbaum_quantization as q


class QuantizationTests(unittest.TestCase):
    def test_linear_allowed_interval(self):
        self.assertEqual(q.allowed([(0, 0), (2, 2)], 1, 0.25), [[0.75, 1.25]])

    def test_disjoint_branches_and_nearest_shift(self):
        iv = q.allowed([(0, 0), (1, 1), (2, 0)], 0.5, 0.1)
        self.assertEqual(len(iv), 2)
        self.assertAlmostEqual(abs(q.nearest(1.0, iv)[1]), 0.4)

        self.assertAlmostEqual(q.nearest(1.55, iv)[1], 0.0)
        self.assertAlmostEqual(q.nearest(1.3, iv)[1], 0.1)

    def test_ordered_assignment_preserves_order(self):
        got = q.ordered_witness([(0, [[0.2, 0.4]]), (1, [[0.3, 0.6]])])
        self.assertEqual(got, [(0, 0.2), (1, 0.3)])
        self.assertIsNone(q.ordered_witness([(0, [[1, 2]]), (1, [[0, 0.5]])]))

    def test_real_inputs_and_vertex_constraints(self):
        metrics, rows = q.calculate()
        self.assertEqual(len(rows), 72)
        self.assertEqual(metrics["counts"]["peak_old_failures"], 27)
        radius = metrics["minimax_shared_bound"]
        self.assertIsNotNone(radius)
        self.assertAlmostEqual(radius, max(r["minimum_absolute_shift"] for r in rows))
        pts = metrics["bounded_witness"]
        self.assertTrue(all(y < v for (_, y), (_, v) in zip(pts, pts[1:])))
        self.assertTrue(all(abs(y - x) <= radius + 1e-14 for x, y in pts))
        self.assertEqual(metrics["counts"]["association_vertices"], 386)
        self.assertEqual(metrics["counts"]["peak_vertices_with_allowed_x"], 72)
        self.assertEqual(metrics["criterion"]["same_x_vertical_T_tolerance"], q.TOL)
        self.assertIsNone(metrics["source_precision"]["confirmed_rounding_interval"])


if __name__ == "__main__":
    unittest.main()
