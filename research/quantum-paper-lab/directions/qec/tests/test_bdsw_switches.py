import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bdsw_switches import (
    argmax_earliest,
    boundaries,
    local_stop,
    step,
    werner,
    yields,
    figure_rows,
    old_grid,
)


class BDSWSwitchesTest(unittest.TestCase):
    def test_recurrence_normalizes_and_acceptance(self):
        for method in ("DR", "DM"):
            accepted, state = step(werner(0.6), method)
            self.assertGreater(accepted, 0)
            self.assertAlmostEqual(sum(state), 1.0, places=14)

    def test_old_anchor_rounds_and_rates(self):
        expected = {
            ("DR", 0.6): (8, 0.00003092686855096975),
            ("DM", 0.6): (5, 0.0020080680901672964),
            ("DR", 0.8): (1, 0.04027360548540607),
            ("DM", 0.8): (1, 0.09318941041848877),
        }
        for (method, f), (rounds, rate) in expected.items():
            got_rounds, got_rate = argmax_earliest(yields(f, method))
            self.assertEqual(got_rounds, rounds)
            self.assertAlmostEqual(got_rate, rate, delta=2e-13)

    def test_page29_local_rule_matches_global_on_old_grid(self):
        for i in range(50):
            f = 0.51 + 0.01 * i
            for method in ("DR", "DM"):
                rates = yields(f, method)
                self.assertEqual(local_stop(rates), argmax_earliest(rates)[0])

    def test_archived_reference(self):
        self.assertEqual(len(old_grid()), 100)
        rows = figure_rows()
        self.assertEqual(len(rows), 182)
        self.assertTrue(all(x["within"] for x in rows))

    def test_boundaries_are_global_round_changes(self):
        for method in ("DR", "DM"):
            for boundary in boundaries(method, scan_points=4000):
                root = boundary["f_boundary"]
                self.assertLessEqual(abs(boundary["rate_crossing_residual"]), 1e-10)
                self.assertEqual(
                    argmax_earliest(yields(root - 1e-7, method))[0],
                    boundary["rounds_left"],
                )
                self.assertEqual(
                    argmax_earliest(yields(root + 1e-7, method))[0],
                    boundary["rounds_right"],
                )
                self.assertEqual(
                    local_stop(yields(root - 1e-7, method)), boundary["rounds_left"]
                )
                self.assertEqual(
                    local_stop(yields(root + 1e-7, method)), boundary["rounds_right"]
                )


if __name__ == "__main__":
    unittest.main()
