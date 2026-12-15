"""Tests for mek_leading.py (Table I leading-error-term cross-check).

Independent assertions about the five pre-specified variants, the leading
coefficients 9 p^2 (A) and 35 p^3 (B), the fixed ten rows and p=0.01 baseline
rule, and the fact that the exact (not the leading) model reproduces the
archived Fig. 5/6 curves.

Pure Python 3 standard library.
"""
import csv
import math
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_leading as ml


class TestLeadingTerms(unittest.TestCase):
    def test_a_leading_coefficient_is_9(self):
        p = Decimal(10) ** -30
        self.assertAlmostEqual(
            float(ml.poly(ml.A_WRONG, p) / p**2), 9.0, places=25)

    def test_b_leading_coefficient_is_35(self):
        # wrong(p) = (1 - 15(1-2p)^7 + 15(1-2p)^8 - (1-2p)^15)/32.
        # Coeff of p^n from (1-2p)^k is C(k,n)(-2)^n; p^0..p^2 vanish.
        def coeff(n):
            total = (1 if n == 0 else 0)
            total -= 15 * math.comb(7, n) * (-2) ** n
            total += 15 * math.comb(8, n) * (-2) ** n
            total -= math.comb(15, n) * (-2) ** n
            self.assertEqual(total % 32, 0)
            return total // 32
        self.assertEqual(coeff(0), 0)
        self.assertEqual(coeff(1), 0)
        self.assertEqual(coeff(2), 0)
        self.assertEqual(coeff(3), 35)

    def test_leading_error_map(self):
        p = Decimal("0.01")
        self.assertEqual(ml.error_map("A", "lead", p), Decimal("9") * p**2)
        self.assertEqual(ml.error_map("B", "lead", p), Decimal("35") * p**3)


class TestReferenceModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper = ml.load_paper()
        with open(ml.DATA / "table1.csv", newline="") as stream:
            cls.old = {r["sequence"]: r for r in csv.DictReader(stream)}

    def test_ten_rows_at_p01(self):
        self.assertEqual(ml.SEQ_ORDER,
                         ["A", "B", "AA", "BA", "AAA", "BB", "BAA",
                          "AAAA", "BBA", "BAAA"])
        self.assertEqual(len(self.paper), 10)
        for seq in ml.SEQ_ORDER:
            self.assertEqual(float(self.old[seq]["paper_cost"]),
                             float(self.paper[seq]["paper_cost"]))

    def test_exact_schedule_matches_prior_run(self):
        for seq in ml.SEQ_ORDER:
            e, cost = ml.schedule(seq, "exact", "exact")
            self.assertAlmostEqual(float(cost), float(self.old[seq]["cost"]),
                                   delta=1e-9, msg=seq + " cost")
            self.assertAlmostEqual(float(e), float(self.old[seq]["error"]),
                                   delta=1e-9, msg=seq + " error")

    def test_exact_error_map_is_u_over_a(self):
        p = Decimal("0.01")
        self.assertEqual(ml.error_map("A", "exact", p),
                         ml.poly(ml.A_WRONG, p) / ml.poly(ml.A_ACCEPT, p))
        wrong, accept = ml.bwracc(p)
        self.assertEqual(ml.error_map("B", "exact", p), wrong / accept)

    def test_acceptance_exact(self):
        p = Decimal("0.01")
        self.assertAlmostEqual(float(ml.acceptance("A", p)),
                               0.9056119460774464, places=14)
        self.assertAlmostEqual(float(ml.acceptance("B", p)),
                               0.860090333670424, places=14)

    def test_display_error(self):
        self.assertEqual(ml.display_error(Decimal("0.0009337052613")),
                         Decimal("0.0009"))
        # exact multi-round A values round up to the next digit ...
        self.assertEqual(ml.display_error(Decimal("7.8739087200e-6")),
                         Decimal("0.000008"))
        self.assertEqual(ml.display_error(Decimal("5.5800254448e-10")),
                         Decimal("0.0000000006"))
        self.assertEqual(ml.display_error(Decimal("2.8023015627e-18")),
                         Decimal("0.000000000000000003"))
        # ... while the leading-error values round to the paper's digits.
        self.assertEqual(ml.display_error(Decimal("7.29e-6")),
                         Decimal("0.000007"))
        self.assertEqual(ml.display_error(Decimal("4.782969e-10")),
                         Decimal("0.0000000005"))
        self.assertEqual(ml.display_error(Decimal("2.0589113209e-18")),
                         Decimal("0.000000000000000002"))

    def test_half_unit(self):
        self.assertEqual(ml.half_unit(Decimal("3.0")), Decimal("0.05"))
        self.assertEqual(ml.half_unit(Decimal("9.4")), Decimal("0.05"))
        self.assertEqual(ml.half_unit(Decimal("1")), Decimal("0.5"))
        self.assertEqual(ml.half_unit(Decimal("1.8")), Decimal("0.05"))

    def test_baseline_is_shortest_pure_B(self):
        # AA error 7.87e-6: B (3.6e-5) is not better, BB (1.6e-12) is.
        e, _ = ml.schedule("AA", "exact", "exact")
        self.assertEqual(ml.baseline(e, "exact", "exact")[0], "BB")
        # AAAA error 2.8e-18: BBB is the first pure-B prefix that qualifies.
        e, _ = ml.schedule("AAAA", "exact", "exact")
        self.assertEqual(ml.baseline(e, "exact", "exact")[0], "BBB")


class TestVariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper = ml.load_paper()

    def _variant(self, label):
        for lab, a_model, b_model in ml.VARIANTS:
            if lab == label:
                return a_model, b_model
        raise KeyError(label)

    def _pass_fail(self, label):
        a_model, b_model = self._variant(label)
        res = [ml.evaluate(s, self.paper[s], a_model, b_model,
                           label == "err_col_lead") for s in ml.SEQ_ORDER]
        passed = [r["sequence"] for r in res if r["passed"]]
        failed = [r["sequence"] for r in res if not r["passed"]]
        err_ok = sum(r["err_ok"] for r in res)
        return passed, failed, err_ok

    def test_exact_variant_seven_rows(self):
        passed, failed, err_ok = self._pass_fail("exact")
        self.assertEqual(len(passed), 7)
        self.assertEqual(failed, ["AA", "AAA", "AAAA"])
        self.assertEqual(err_ok, 7)

    def test_unified_lead_error_column_all_ten(self):
        _, failed, err_ok = self._pass_fail("lead")
        self.assertEqual(err_ok, 10)
        self.assertEqual(failed, ["AAAA"])  # cost of AAAA is 0.173 below 696.6

    def test_a_lead_error_column_all_ten(self):
        passed, failed, err_ok = self._pass_fail("a_lead")
        self.assertEqual(err_ok, 10)
        self.assertEqual(len(passed), 9)
        self.assertEqual(failed, ["AAAA"])

    def test_b_lead_leaves_a_chain_exact(self):
        passed, failed, err_ok = self._pass_fail("b_lead")
        self.assertEqual(passed, ["A", "B", "BA", "BB", "BAA", "BBA", "BAAA"])
        self.assertEqual(failed, ["AA", "AAA", "AAAA"])
        self.assertEqual(err_ok, 7)

    def test_err_col_lead(self):
        passed, failed, err_ok = self._pass_fail("err_col_lead")
        self.assertEqual(err_ok, 10)
        self.assertEqual(len(passed), 9)
        self.assertEqual(failed, ["AAAA"])

    def test_aaaa_cost_fails_in_every_variant(self):
        for label in ("exact", "lead", "a_lead", "b_lead", "err_col_lead"):
            a_model, b_model = self._variant(label)
            rec = ml.evaluate("AAAA", self.paper["AAAA"], a_model, b_model,
                              label == "err_col_lead")
            self.assertFalse(rec["cost_ok"], label)
            self.assertTrue(rec["fac_ok"], label)
            self.assertFalse(rec["passed"], label)
        # The error column is only restored by an A-leading hypothesis.
        for label in ("lead", "a_lead", "err_col_lead"):
            a_model, b_model = self._variant(label)
            rec = ml.evaluate("AAAA", self.paper["AAAA"], a_model, b_model,
                              label == "err_col_lead")
            self.assertTrue(rec["err_ok"], label)
        for label in ("exact", "b_lead"):
            a_model, b_model = self._variant(label)
            rec = ml.evaluate("AAAA", self.paper["AAAA"], a_model, b_model,
                              label == "err_col_lead")
            self.assertFalse(rec["err_ok"], label)

    def test_row_values_under_unified_lead(self):
        aa = ml.evaluate("AA", self.paper["AA"], "lead", "lead")
        self.assertEqual(ml.display_error(aa["error"]), Decimal("0.000007"))
        self.assertAlmostEqual(float(aa["cost"]), 27.8550334750, places=6)
        aaaa = ml.evaluate("AAAA", self.paper["AAAA"], "lead", "lead")
        self.assertEqual(ml.display_error(aaaa["error"]), Decimal("0.000000000000000002"))
        self.assertAlmostEqual(float(aaaa["cost"]), 696.4266075597, places=6)


class TestFigureCrosscheck(unittest.TestCase):
    def test_exact_reproduces_figures_lead_does_not(self):
        fig = ml.figure_crosscheck()
        self.assertEqual(fig["figure5"]["skipped"], 0)
        self.assertEqual(fig["figure5"]["checked"], 1085)
        self.assertEqual(fig["figure5"]["exact_pass"], 1085)
        self.assertEqual(fig["figure6"]["checked"], 553)
        self.assertEqual(fig["figure6"]["exact_pass"], 553)
        self.assertLess(fig["figure5"]["lead_pass"], fig["figure5"]["exact_pass"])
        self.assertLess(fig["figure6"]["lead_pass"], fig["figure6"]["exact_pass"])
        self.assertGreater(fig["figure6"]["lead_pass"], 0)
        self.assertGreater(fig["figure5"]["lead_pass"], 0)


if __name__ == "__main__":
    unittest.main()
