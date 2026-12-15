"""Tests of physical probability mixing and conservative certificates."""

import importlib.util
import math
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import ed8a_envelope as e


class EnvelopeTests(unittest.TestCase):
    def test_inverse(self):
        for n in (1, 4, 20):
            for p in (0.0001, 0.03, 0.2):
                self.assertAlmostEqual(e.inverse(e.base.lepr(p, n), n), p)

    def test_probability_not_ratio_average(self):
        a = [(p, p, p) for p in (0.01, 0.1)]
        b = [(p, p, p) for p in (0.005, 0.09)]
        w = (0.5, 0.5)
        value = e.bounds([w], a, b, 20)[0]
        correct = e.base.lepr(0.055, 20) / e.base.lepr(0.0475, 20)
        wrong = (
            sum(e.base.lepr(x[0], 20) / e.base.lepr(y[0], 20) for x, y in zip(a, b)) / 2
        )
        self.assertAlmostEqual(value, correct)
        self.assertGreater(abs(value - wrong), 0.2)

    def test_box_covers_interior(self):
        a = [(0.03, 0.025, 0.035), (0.08, 0.07, 0.09), (0.02, 0.018, 0.022)]
        b = [(0.01, 0.009, 0.011), (0.04, 0.035, 0.045), (0.015, 0.012, 0.018)]
        lo, hi = e.bounds(e.simplex(3), a, b, 4, True)
        for w in ((0.2, 0.3, 0.5), (1.0, 0.0, 0.0), (0.5, 0.5, 0.0)):
            q = e.bounds([w], a, b, 4)
            self.assertLessEqual(lo, q[0])
            self.assertGreaterEqual(hi, q[1])

    def test_certificates(self):
        a = [(p, p, p) for p in (0.02, 0.03)]
        b = [(p, p, p) for p in (0.01, 0.015)]
        self.assertEqual(e.solve([(a, b, 1, 1.9, 2.1)], 2)["status"], "feasible")
        self.assertEqual(e.solve([(a, b, 1, 4.0, 5.0)], 2)["status"], "excluded")
        self.assertEqual(
            e.solve([(a, b, 1, 1.9, 2.1)], 2, limit=0)["status"], "unresolved"
        )

    def test_concave_pruning_keeps_feasible_mixtures(self):
        a = [(p, p - 0.0001, p + 0.0001) for p in (0.03, 0.08, 0.02)]
        b = [(p, p - 0.0001, p + 0.0001) for p in (0.01, 0.04, 0.015)]
        for n in (1, 4, 20):
            for i in range(11):
                for j in range(11 - i):
                    w = (i / 10, j / 10, (10 - i - j) / 10)
                    r = e.bounds([w], a, b, n)[0]
                    self.assertFalse(
                        e.impossible(
                            e.simplex(3), a, b, n, r - 0.00001, r + 0.00001, False
                        )
                    )
                    self.assertFalse(
                        e.impossible(
                            e.simplex(3), a, b, n, r - 0.00001, r + 0.00001, True
                        )
                    )

    def test_archive_grid(self):
        values, rows = e.load()
        self.assertEqual(len(values), 80)
        self.assertEqual(len(rows), 60)
        self.assertEqual(sum("initial_idle" in v for v in values.values()), 12)
        self.assertTrue(all(len(v) >= 4 for v in values.values()))


if __name__ == "__main__":
    unittest.main()
