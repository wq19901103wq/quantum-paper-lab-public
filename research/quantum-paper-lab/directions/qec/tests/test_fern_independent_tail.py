import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_independent_tail as ft


class FernIndependentTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json

        cls.result = json.loads(
            (
                Path(ft.__file__).resolve().parents[1]
                / "results/fern-independent-tail-20261218/metrics.json"
            ).read_text()
        )

    def test_central_bounds_and_parity_ratio_are_finite(self):
        q, a = 0.11, 0.2
        for n in (513, 514, 515, 516):
            self.assertTrue(ft.central_log_lower(n, q) < 0)
            self.assertTrue(ft.same_parity_log_ratio(n, q, a) > 0)

    def test_finite_entropy_against_explicit_sum(self):
        for n in (5, 24, 127):
            self.assertAlmostEqual(
                ft.stable_phase_entropy(n, 0.4),
                ft.fi.phase_flip_entropy(n, 0.4),
                delta=1e-12,
            )
        for row in self.result["rows"]:
            tail = row["tail_at_conservative_root_lower"]
            if tail["finite_gap_lengths_evaluated"]:
                self.assertGreater(
                    tail["minimum_finite_lower_residual_over_moment_power"], 1e-9
                )
                n = tail["finite_gap_lengths_evaluated"][-1]
                residual, error = ft.stable_residual(
                    row["n1"],
                    n,
                    row["reference_root_bracket"][0],
                    ft.fi.ENTROPY_TOLERANCE,
                )
                self.assertGreater(residual - error, 1e-9 * tail["moment_A"] ** n)

    def test_ratio_by_direct_log_difference(self):
        import math

        for n in (513, 514, 1067, 3554):
            q, a = 0.37, 0.91
            ratio = (
                ft.central_log_lower(n + 2, q)
                - ft.central_log_lower(n, q)
                - 2 * math.log(a)
            )
            self.assertAlmostEqual(
                ft.same_parity_log_ratio(n, q, a), ratio, delta=3e-11
            )

    def test_all_eight_long_tails_are_excluded(self):
        result = self.result
        self.assertEqual(len(result["rows"]), 8)
        for row in result["rows"]:
            tail = row["tail_at_conservative_root_lower"]
            self.assertTrue(row["paper_value_passed"])
            self.assertEqual(tail["unresolved_lengths"], [])
            self.assertEqual(tail["unexcluded_infinite_tail"], [])
            for bound in tail["parity_tail"].values():
                self.assertGreater(bound["log_lower_over_moment_power"], 0)
                self.assertGreater(bound["log_same_parity_step_ratio"], 0)

    def test_finite_gap_is_accounted_for(self):
        result = self.result
        for row in result["rows"]:
            tail = row["tail_at_conservative_root_lower"]
            bounds = tail["finite_gap_checked"]
            if bounds:
                lo, hi = bounds
                self.assertEqual(lo, 513)
                expected = list(range(lo, hi + 1))
            else:
                expected = []
            covered = (
                tail["finite_gap_lengths_evaluated"]
                + tail["finite_gap_analytic_excluded"]
            )
            self.assertEqual(sorted(covered), expected)


if __name__ == "__main__":
    unittest.main()
