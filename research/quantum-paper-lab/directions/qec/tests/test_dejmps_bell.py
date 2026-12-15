"""Check the two-round lemma, global bound, figure 2, and reproducible outputs."""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dejmps_bell as bell


class BellDiagonalBoundTest(unittest.TestCase):
    def test_two_round_lemma_premises(self):
        for ia in range(11):
            A = 0.5 + 0.05 * ia
            r = 1.0 - A
            f = A * A + (1.0 - A) ** 2
            for i in range(11):
                B = r * i / 10.0
                for j in range(11 - i):
                    C = r * j / 10.0
                    D = r * (10 - i - j) / 10.0
                    S = (A + B) ** 2 + (C + D) ** 2
                    U = A * A + B * B + 2.0 * C * D
                    self.assertGreaterEqual(U + 1e-12, S / 2.0)
                    self.assertLessEqual(U, f + 1e-12)
                    a, b, c, d = A, B, C, D
                    n1 = (a + b) ** 2 + (c + d) ** 2
                    a, b, c, d = (
                        (a * a + b * b) / n1,
                        2 * c * d / n1,
                        (c * c + d * d) / n1,
                        2 * a * b / n1,
                    )
                    n2 = (a + b) ** 2 + (c + d) ** 2
                    self.assertLessEqual(n1 * n2, f + 1e-12)

    def test_global_bound_and_endpoint(self):
        b = bell.global_bound()
        self.assertEqual(b["ratio"], 178.523362)
        self.assertEqual(b["single_round_ratio"], 357.046723)
        self.assertTrue(b["strictly_below_1000"])
        self.assertLess(dict(b)["ratio"], 178.524)
        exact = ((9**10) * 10**6 + 2 * 5**10 - 1) // (2 * 5**10)
        self.assertEqual(exact, 178523362)

    def test_known_werner_and_asymmetric_values(self):
        w = lambda A: bell.ratio(A, (1.0 - A) / 3.0, (1.0 - A) / 3.0, (1.0 - A) / 3.0)
        self.assertAlmostEqual(w(0.5), 0.6525713575532333, places=12)
        self.assertAlmostEqual(w(0.55), 3.10351296610255, places=12)
        self.assertAlmostEqual(w(1.0), 1.0, places=15)
        self.assertAlmostEqual(
            bell.ratio(0.535, 0.0, 0.0, 0.465), 10.475463251040738, places=11
        )
        ref = bell.refine_edge()
        self.assertAlmostEqual(ref["ratio"], 10.488736513031, places=10)
        self.assertLess(ref["ratio"], bell.global_bound()["ratio"])

    def test_figure2_points(self):
        summary, rows = bell.check_figure2()
        self.assertEqual(len(rows), 11)
        self.assertTrue(summary["passed"])
        self.assertLessEqual(summary["max_abs_diff"], 1.0 / 147.0)
        self.assertLess(summary["max_abs_diff_vs_archived_simulation"], 1e-12)
        self.assertLess(summary["max_abs_diff_vs_archived_bennett"], 1e-12)
        for row in rows:
            self.assertEqual(len(row), 8)
            self.assertTrue(row[5])

    def test_complete_outputs(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            out1, out2 = Path(d1) / "metrics.json", Path(d2) / "metrics.json"
            bell.run(out1)
            bell.run(out2)
            raw = out1.read_bytes()
            self.assertEqual(raw, out2.read_bytes())
            self.assertNotIn(b"\r", raw)
            self.assertNotIn(d1.encode(), raw)
            metrics = json.loads(raw)
            self.assertEqual(metrics["global_upper_bound"]["ratio"], 178.523362)
            grid = metrics["grid"]
            self.assertEqual(grid["points"], 60095)
            self.assertEqual(grid["werner_points"], 695)
            self.assertEqual(grid["distinct_werner_states"], 101)
            self.assertEqual(grid["distinct_states"], 59501)
            self.assertEqual(grid["interior_points"], 49600)
            self.assertEqual(grid["non_werner_points"], 59400)
            self.assertEqual(grid["boundary_points"], 10495)
            self.assertEqual(grid["max_at"], [0.535, 0.0, 0.0, 0.465])
            csv_bytes = out1.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv_bytes)
            with out1.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as f:
                table = list(csv.reader(f))
            self.assertEqual(len(table), 12)
            self.assertEqual(len(table[0]), 8)


if __name__ == "__main__":
    unittest.main()
