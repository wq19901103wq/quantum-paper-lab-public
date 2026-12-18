from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import birnbaum_symmetry as s


class SymmetryTests(unittest.TestCase):
    def test_absolute_axis_reflection(self):
        self.assertEqual(s.clipped_abs([[-3, -2], [-1, 1], [2, 3]]), [[0, 1], [2, 3]])

    def test_pair_intersection_and_unbalanced_counts(self):
        left = [{"abs_x": 1.0, "abs_intervals": [[0.9, 1.1]]}]
        right = [
            {"abs_x": 1.02, "abs_intervals": [[1.01, 1.03]]},
            {"abs_x": 2.0, "abs_intervals": []},
        ]
        n, pairs = s.max_matching(left, right)
        self.assertEqual(n, 1)
        self.assertEqual(len(pairs), 1)
        self.assertAlmostEqual(pairs[0][2], 1.01)

    def test_index_order_alone_is_insufficient(self):
        rows = [
            {"abs_x": i, "abs_intervals": [[j, j]]} for i, j in [(1.0, 2.0), (2.0, 1.0)]
        ]
        n, _, _, _, relaxed = s.optimize(rows, rows)
        self.assertEqual((n, relaxed), (1, 2))

    def test_later_interval_and_smaller_endpoint(self):
        import itertools

        def rows(options):
            return [
                dict(abs_x=i, abs_intervals=[[x, x] for x in row])
                for i, row in enumerate(options)
            ]

        left = rows([[1, 3], [3, 4], [2, 5], [3, 6]])
        right = rows([[1, 3], [2, 4], [2, 5], [3, 6]])
        for radius in (1, 2, 3, 4):
            expected = 0
            for length in range(1, 5):
                for a in itertools.combinations(range(4), length):
                    for b in itertools.combinations(range(4), length):
                        for nodes in itertools.combinations(range(1, 7), length):
                            if all(
                                [u, u] in left[i]["abs_intervals"]
                                and [u, u] in right[j]["abs_intervals"]
                                and max(abs(i - u), abs(j - u)) <= radius
                                for i, j, u in zip(a, b, nodes)
                            ):
                                expected = length
            self.assertEqual(s.max_matching(left, right, radius)[0], expected)

    def test_real_archived_comparison(self):
        metrics, rows = s.calculate()
        t = metrics["transmission_common_mirror_grid"]
        self.assertEqual(len(rows), 72)
        self.assertEqual((t["left_points"], t["right_points"]), (35, 37))
        self.assertEqual(t["paired_points"] + t["unpaired_left"], 35)
        self.assertEqual(t["paired_points"] + t["unpaired_right"], 37)
        self.assertEqual(len(t["assignment"]), t["paired_points"])
        self.assertEqual(
            metrics["association_same_constraint"]["left_points"]
            + metrics["association_same_constraint"]["right_points"],
            386,
        )
        self.assertTrue(all(r["interval_count"] > 0 for r in rows))
        for data in (t, metrics["association_same_constraint"]):
            nodes = [r["assigned_abs_node"] for r in data["assignment"]]
            self.assertTrue(all(x < y for x, y in zip(nodes, nodes[1:])))
            lo, hi = data["minimum_max_displacement_bracket"]
            self.assertLessEqual(hi - lo, 1e-9)
            for a, x in zip(data["assignment"], nodes):
                self.assertTrue(any(l <= x <= h for l, h in a["common_abs_intervals"]))
                self.assertLessEqual(a["max_abs_displacement"], hi + 1e-14)


if __name__ == "__main__":
    unittest.main()
