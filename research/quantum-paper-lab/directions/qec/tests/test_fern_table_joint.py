import unittest
from scripts import fern_table_joint as study


class FernTableJointTests(unittest.TestCase):
    def test_complete_directly_comparable_cells(self):
        d = study.build()
        self.assertEqual(d["cells"], 32)
        self.assertEqual(d["summary"]["all"]["primary_pass"], 10)
        self.assertEqual(d["summary"]["III"]["cells"], 9)
        self.assertEqual(d["summary"]["IV"]["cells"], 9)

    def test_family_coverage_and_parenthesis_readings(self):
        d = study.build()
        self.assertEqual(d["summary"]["five-qubit"]["cells"], 9)
        self.assertEqual(d["summary"]["steane"]["cells"], 9)
        self.assertTrue(
            all(x["rounded_3se_gap_pp"] == 0 for x in d["comparisons"] if "se_pp" in x)
        )
        self.assertEqual(d["comparisons"][-1]["table"], "IV")
        self.assertEqual(d["comparisons"][-1]["level"], 7)

    def test_family_and_exact(self):
        d = study.build()
        self.assertEqual(d["total_pass"]["all"], 21)
        self.assertEqual(sum("se_pp" in x for x in d["comparisons"]), 18)
        self.assertTrue(2.99 < d["simultaneous_95"]["critical"] < 3.0)
        self.assertEqual(
            d["summary"]["all"]["overlap_with_simultaneous_95"]["rounded"], 18
        )
        for r in d["comparisons"]:
            if "se_pp" not in r:
                continue
            self.assertAlmostEqual(
                r["truncated_lo_pct"],
                float(r["printed"].replace("(", "").replace(")", "")),
            )
            self.assertAlmostEqual(
                r["truncated_hi_pct"] - r["truncated_lo_pct"], 0.0001
            )
            self.assertGreater(r["bonferroni_hi_pct"], r["estimate_pct"])
