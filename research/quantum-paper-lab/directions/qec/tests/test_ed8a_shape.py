import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ed8a_shape as s


class ShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values, cls.points, cls.rows = s.load()

    def test_grid_and_old_windows(self):
        self.assertEqual(len(self.values), 80)
        self.assertEqual(len(self.points), 60)
        windows = [r for r in self.rows if r["window_lo"]]
        self.assertEqual(len(windows), 6)
        self.assertEqual(
            [(float(r["window_lo"]), float(r["window_hi"])) for r in windows],
            [
                (1.95, 2.05),
                (2.02, 2.10),
                (1.95, 2.05),
                (1.67, 1.75),
                (1.95, 2.05),
                (1.59, 1.67),
            ],
        )

    def test_kl_inversion_and_edges(self):
        for k in (0, 15, 937, 100000, 200000):
            lo, hi = s.interval(k, 200000)
            q = k / 200000
            self.assertLessEqual(lo, q)
            self.assertGreaterEqual(hi, q)
            if k:
                self.assertAlmostEqual(s.kl(q, lo), math.log(9600) / 200000, places=12)
            if k < 200000:
                self.assertAlmostEqual(s.kl(q, hi), math.log(9600) / 200000, places=12)

    def test_probability_before_ratio_counterexample(self):
        p = self.points[19]
        w = (0.5, 0.5, 0)
        average = (s.ratio((1, 0, 0), p) + s.ratio((0, 1, 0), p)) / 2
        self.assertGreater(abs(s.ratio(w, p) - average), 0.01)

    def test_interval_bound_and_minimax(self):
        vs = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        lb = s.lower(vs, self.points)
        for i in range(11):
            for j in range(11 - i):
                self.assertLessEqual(
                    lb, s.score((i / 10, j / 10, (10 - i - j) / 10), self.points)
                )
        result = s.solve(self.points)
        self.assertGreater(result["lower"], 17.04)
        self.assertLess(result["upper"], 17.06)
        self.assertLess(result["upper"] - result["lower"], 0.02)
        self.assertAlmostEqual(s.score(result["weights"], self.points), result["upper"])

    def test_simultaneous_counterexample_shared_rates(self):
        w = (0, 0, 1)
        witness = s.outer_witness(w, self.values, self.points)
        self.assertIsNotNone(witness)
        for (d, n), a in self.values.items():
            rate = witness[f"{d},{n}"]
            p = -math.expm1(n * math.log1p(-2 * rate)) / 2
            self.assertLessEqual(s.mix(w, a, 1) - 1e-14, p)
            self.assertLessEqual(p, s.mix(w, a, 2) + 1e-14)
        for row, p in zip(self.rows, self.points):
            d, n = row["distance"], row["rounds"]
            r = witness[f"{d},{n}"] / witness[f"{d + 2},{n}"]
            self.assertLessEqual(abs(r - p[3]), p[4] + 1e-12)

    def test_pure_reuses_old_results(self):
        expected = (0.20555467420211707, 0.42684620322040057, 0.07140154797448513)
        for i, e in enumerate(expected):
            w = tuple(float(i == j) for j in range(3))
            self.assertAlmostEqual(
                sum(abs(s.ratio(w, p) - p[3]) for p in self.points) / 60, e
            )


if __name__ == "__main__":
    unittest.main()
