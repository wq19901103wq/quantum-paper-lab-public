import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from atomflow_clock import exact_interval, load, evaluate, T0


class ClockIntervalTests(unittest.TestCase):
    def test_full_interval_excludes_original_and_has_109_constraints(self):
        packets, moves, chart, scale = load()
        low, high, lower, upper, constraints = exact_interval(
            packets, moves, chart, scale
        )
        self.assertEqual(len(constraints), 109)
        self.assertGreater(low, 0.0)
        self.assertLess(high, 0.7745)
        self.assertLessEqual(low, high)
        self.assertIsNotNone(lower)
        self.assertIsNotNone(upper)

    def test_exact_piecewise_affine_interval_endpoints(self):
        packets, moves, chart, scale = load()
        low, high, *_ = exact_interval(packets, moves, chart, scale)
        self.assertAlmostEqual(low, 0.773658039177, places=10)
        self.assertAlmostEqual(high, 0.774341648590, places=10)

    def test_fifo_at_and_beyond_derived_limits(self):
        packets, moves, chart, scale = load()
        low, high, *_ = exact_interval(packets, moves, chart, scale)
        stamps = [int(p["stamp"]) for p in packets]
        estimate = (float(packets[-1]["shown_ms"]) - T0) / (stamps[-1] - stamps[0])
        for period, valid in [
            (low, True),
            (high, True),
            (low - 1e-7, False),
            (high + 1e-7, False),
            (estimate, True),
        ]:
            rows = evaluate(
                [T0 + (x - 2) * period for x in stamps],
                moves,
                chart,
                scale,
                "test",
                stamps,
            )
            self.assertEqual(all(r["within_1px"] for r in rows), valid)
            if period == estimate:
                self.assertEqual(
                    sum(
                        r["series"] == "generation"
                        and 1 < r["packet"] < 22
                        and r["within_1px"]
                        for r in rows
                    ),
                    20,
                )


if __name__ == "__main__":
    unittest.main()
