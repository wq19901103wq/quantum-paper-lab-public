"""Independent objective checks and archive regressions."""

import importlib.util
import math
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "order", Path(__file__).resolve().parents[1] / "scripts/atommovr_order.py"
)
o = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(o)


class OrderTests(unittest.TestCase):
    def test_exact_power(self):
        x = [2, 4, 9, 17, 30]
        f = o.fit(x, [3.2 * n**1.7 for n in x])
        self.assertAlmostEqual(f["b"], 1.7, places=7)
        self.assertAlmostEqual(f["c"], 3.2, places=6)

    def test_weighted_stationarity_and_not_log_regression(self):
        x, y = [1, 2, 4, 8, 16], [1, 2.3, 3.1, 10, 12]
        f = o.fit(x, y)
        # Independently evaluate the original two-parameter objective and gradients.
        q = [f["c"] * n ** f["b"] / t for n, t in zip(x, y)]
        self.assertAlmostEqual(sum((v - 1) * v for v in q), 0, places=8)
        self.assertAlmostEqual(
            sum((v - 1) * v * math.log(n) for v, n in zip(q, x)), 0, places=6
        )
        lx, ly = list(map(math.log, x)), list(map(math.log, y))
        mx, my = sum(lx) / 5, sum(ly) / 5
        log_b = sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum(
            (a - mx) ** 2 for a in lx
        )
        self.assertGreater(abs(log_b - f["b"]), 0.001)
        for shift in [-0.01, 0.01]:
            b = f["b"] + shift
            z = [n**b / t for n, t in zip(x, y)]
            c = sum(z) / sum(v * v for v in z)
            self.assertGreater(100 * sum((c * v - 1) ** 2 for v in z), f["rss"])

    def test_archive_and_regression(self):
        d = o.load()
        self.assertEqual(sum(len(v) for a in d for v in a), 1800)
        expected = [1.46303295, 1.25097134, 0.84778710]
        for a, b in zip(d, expected):
            self.assertAlmostEqual(
                o.fit(o.N, [sum(v) / 100 for v in a])["b"], b, places=6
            )

    def test_resampling_regression(self):
        result, rows = o.analyze(20)
        self.assertEqual(len(rows), 18)
        self.assertEqual(result["new_simulation_shots"], 0)
        self.assertEqual(result["paired"][0]["order_fraction"], 1.0)
        self.assertTrue(result["robust"])
        self.assertEqual(o.interval([0, 1, 2, 3, 4]), [0.1, 3.9])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            o.fit([1, 2, 3], [1, 0, 2])


if __name__ == "__main__":
    unittest.main()
