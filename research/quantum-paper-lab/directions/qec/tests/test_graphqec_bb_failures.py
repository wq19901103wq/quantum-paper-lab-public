"""Checks for archived BB-code failure decomposition."""

import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/graphqec_bb_failures.py"
spec = importlib.util.spec_from_file_location("bb_failures", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class BBFailureTests(unittest.TestCase):
    def test_four_rows_and_nonduplicated_budgets(self):
        result = m.calculate()
        self.assertEqual(len(result["rows"]), 4)
        for row in result["rows"]:
            loc = row["fixed_local"]
            self.assertEqual(loc["agreement"], "within")
            self.assertLess(abs(loc["delta_vs_release"]), loc["three_se_low"])
            self.assertGreater(
                abs(loc["delta_vs_print"]),
                row["initial_submission"]["printed_half_last_place"],
            )
        rows = {(x["code"], x["decoder"]): x for x in result["rows"]}
        self.assertEqual(
            rows[("BB72", "GraphQEC")]["initial_submission"]["shots"], 80000
        )
        self.assertEqual(rows[("BB72", "BP-OSD")]["fixed_local"]["shots"], 400000)
        self.assertEqual(rows[("BB144", "GraphQEC")]["fixed_local"]["shots"], 400000)
        self.assertEqual(rows[("BB144", "BP-OSD")]["fixed_local"]["shots"], 80000)
        self.assertEqual(rows[("BB144", "GraphQEC")]["fixed_local"]["wrong_bits"], 5465)

    def test_decomposition_multiplies_to_s11(self):
        result = m.calculate()
        self.assertEqual(len(result["decompositions"]), 4)
        for row in result["decompositions"]:
            self.assertAlmostEqual(
                row["product_check"], row["s11_multiplier"], places=13
            )
            self.assertLess(abs(row["product_residual"]), 1e-12)
            self.assertGreater(row["s11_nonlinear_correction"], 0)

    def test_conditional_mean_is_failure_conditioned(self):
        rows = m.calculate()["rows"]
        for row in rows:
            for version in ("initial_submission", "fixed_local"):
                v = row[version]
                self.assertAlmostEqual(
                    v["mean_wrong_bits_given_failure"],
                    v["wrong_bits"] / v["failed_shots"],
                )
                self.assertAlmostEqual(
                    v["block_error_probability"]
                    * v["mean_wrong_bits_given_failure"]
                    / 12,
                    v["raw_wrong_bit_rate"],
                )


if __name__ == "__main__":
    unittest.main()
