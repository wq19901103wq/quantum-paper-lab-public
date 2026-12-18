import sys
import unittest
from decimal import Decimal, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_exponents as mek


class MekExponentTests(unittest.TestCase):
    def setUp(self):
        ctx = self.enterContext(localcontext())
        ctx.prec = 80

    def test_full_vs_leading(self):
        for kind, error in (
            ("A", "0.0009337052612719046"),
            ("B", "0.00003608768396532329"),
        ):
            self.assertLess(
                abs(mek.round_data(kind, Decimal("0.01"))[2] - Decimal(error)),
                Decimal("1e-18"),
            )
        rows = mek.compute()["A_fixed_rounds"]
        self.assertTrue(
            all(
                Decimal(b["full_error"]) < Decimal(a["full_error"])
                and Decimal(b["ratio"]) > Decimal(a["ratio"])
                for a, b in zip(rows, rows[1:])
            )
        )

    def test_independent_exponent_references_and_tolerances(self):
        result = mek.compute()["exponents"]
        expected_a = Decimal(1) / (Decimal(5).ln() / Decimal(2).ln())
        expected_b = Decimal(1) / (Decimal(15).ln() / Decimal(3).ln())
        self.assertLess(
            abs(Decimal(5) ** Decimal(result["A"]["value"]) - 2), Decimal("1e-75")
        )
        self.assertLess(
            abs(Decimal(15) ** Decimal(result["B"]["value"]) - 3), Decimal("1e-75")
        )
        self.assertLess(abs(expected_a - Decimal("0.43")), Decimal("0.005"))
        self.assertLess(abs(expected_b - Decimal("0.4")), Decimal("0.05"))

    def test_acceptance_and_output_rate_normalization(self):
        for kind, inputs, outputs in (("A", 10, 2), ("B", 15, 1)):
            acc, rate, err = mek.round_data(kind, Decimal("0"))
            self.assertEqual(acc, 1)
            self.assertEqual(rate, Decimal(outputs) / inputs)
            self.assertEqual(err, 0)

    def test_a_closed_form_matches_independent_iteration(self):
        p = Decimal("0.001")
        for l in range(1, 7):
            # Independent recurrence: e_(n+1)=9 e_n^2.
            e = p
            for _ in range(l):
                e = 9 * e * e
            closed = (9 * p) ** (2**l) / 9
            self.assertEqual(mek.a_leading(p, l), e)
            self.assertEqual(e, closed)

    def test_round_boundaries_and_sample_counts(self):
        self.assertEqual(mek.a_leading(Decimal(0), 3), 0)
        self.assertEqual(mek.a_leading(Decimal("0.001"), 0), Decimal("0.001"))
        data = mek.compute()
        self.assertEqual(len(data["round_samples"]), 6)
        self.assertEqual(
            [r["rounds"] for r in data["A_fixed_rounds"]], list(range(1, 7))
        )


if __name__ == "__main__":
    unittest.main()
