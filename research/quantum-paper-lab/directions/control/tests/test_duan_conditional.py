import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_conditional as dc


class ConditionalTest(unittest.TestCase):
    def test_every_prefix_is_uniform(self):
        data = dc.build()
        self.assertTrue(data["all_checks_passed"])
        self.assertEqual(
            len(data["rows"]), sum((n + 1) * (n + 2) // 2 for n in range(2, 11))
        )
        for n in range(2, 11):
            rows, maxdev, _ = dc.compute_n(n)
            self.assertLessEqual(maxdev, dc.TOL)
            for row in rows:
                self.assertLessEqual(abs(row["uniform_delta"]), dc.TOL)
                self.assertLessEqual(
                    abs(row["max_record_probability_deviation_from_baseline"]), dc.TOL
                )
                self.assertAlmostEqual(
                    row["per_record_probability"],
                    row["per_record_analytic_baseline"],
                    delta=dc.TOL,
                )

    def test_changed_branch_is_detected(self):
        from unittest.mock import patch

        # Swapping h/v leaves the symmetric count distribution unchanged.
        with patch.object(
            dc.clicks, "channel", side_effect=lambda a, b, mu: (mu, 1 - mu)
        ):
            _, _, error = dc.compute_n(3)
            self.assertEqual(error, 1.0)

    def test_absolute_fidelity_error(self):
        for n in range(2, 11):
            rows, _, maxerr = dc.compute_n(n)
            self.assertLessEqual(maxerr, dc.TOL)
            for row in rows:
                self.assertEqual(
                    row["dicke_fidelity_abs_error"], abs(1.0 - row["dicke_fidelity"])
                )

    def test_last_step_binomial_and_difference(self):
        for n in range(2, 11):
            rows, _, _ = dc.compute_n(n)
            for row in rows:
                if row["m"] == n:
                    paper = math.comb(n, row["k_h"]) / 2**n
                    self.assertAlmostEqual(
                        row["paper_binomial_final_only"], paper, places=15
                    )
                    self.assertAlmostEqual(
                        row["model_minus_paper_delta"], 1 / (n + 1) - paper, places=15
                    )
                else:
                    self.assertIsInstance(row["paper_binomial_final_only"], str)

    def test_purity_and_entropy(self):
        for n in range(2, 11):
            rows, _, _ = dc.compute_n(n)
            for row in rows:
                m = row["m"]
                self.assertAlmostEqual(row["order_coarse_purity"], 1.0)
                self.assertAlmostEqual(row["order_coarse_entropy_nats"], 0.0)
                self.assertAlmostEqual(
                    row["unread_polarization_purity"], 1 / (m + 1), places=12
                )
                self.assertAlmostEqual(
                    row["unread_polarization_entropy_nats"], math.log(m + 1), places=12
                )


if __name__ == "__main__":
    unittest.main()
