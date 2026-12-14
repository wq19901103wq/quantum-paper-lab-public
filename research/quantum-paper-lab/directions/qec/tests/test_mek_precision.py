"""Tests for mek_precision.py (Table I high-precision recomputation).

Independent checks against the closed-form polynomials, the prior run's
table1.csv, and the pre-specified rounding/truncation grid and monotone
interval diagnostics.  Pure standard library.
"""
import csv
import sys
import unittest
from decimal import Decimal, getcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_precision as mp


class TestMekPrecision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        getcontext().prec = mp.PREC
        cls.paper = mp.load_paper()

    def test_reference_matches_prior_run(self):
        with open(mp.DATA / "table1.csv", newline="") as stream:
            old = {r["sequence"]: r for r in csv.DictReader(stream)}
        for seq in mp.SEQ_ORDER:
            e, cost = mp.schedule(seq, mp.P0)
            self.assertAlmostEqual(float(cost), float(old[seq]["cost"]), delta=1e-9,
                                   msg=f"{seq} cost")
            self.assertAlmostEqual(float(e), float(old[seq]["error"]), delta=1e-9,
                                   msg=f"{seq} error")
        # Display (one significant figure, half up) matches the paper on the
        # seven rows that pass and differs on the three failing rows.
        for seq, expect in [("A", True), ("B", True), ("BA", True), ("BB", True),
                            ("BAA", True), ("BBA", True), ("BAAA", True),
                            ("AA", False), ("AAA", False), ("AAAA", False)]:
            e, _ = mp.schedule(seq, mp.P0)
            self.assertEqual(mp.display_error(e) == self.paper[seq]["paper_error"],
                             expect, seq)

    def test_reference_pass_pattern(self):
        rows = [mp.evaluate(s, self.paper[s]) for s in mp.SEQ_ORDER]
        self.assertEqual(7, sum(r["passed"] for r in rows))
        self.assertEqual(["AA", "AAA", "AAAA"],
                         [r["sequence"] for r in rows if not r["passed"]])

    def test_rounding_helpers(self):
        self.assertEqual(mp.round_sig(Decimal("0.9056119461"), 3, "half_up"),
                         Decimal("0.906"))
        self.assertEqual(mp.round_sig(Decimal("0.9056119461"), 3, "trunc"),
                         Decimal("0.905"))
        self.assertEqual(mp.display_error(Decimal("1.1722486291846e-8")),
                         Decimal("0.00000001"))
        self.assertEqual(mp.half_unit(Decimal("3.0")), Decimal("0.05"))
        self.assertEqual(mp.half_unit(Decimal("9")), Decimal("0.5"))
        self.assertEqual(mp.half_unit(Decimal("1.8")), Decimal("0.05"))

    def test_exact_schedule_against_decimal_reference(self):
        # A- and B-polynomial closed forms evaluated at p = 0.01 by hand.
        p = Decimal(".01")
        wrong, acc = mp.poly(mp.A_WRONG, p), mp.poly(mp.A_ACCEPT, p)
        self.assertAlmostEqual(float(acc), 0.9056119460774464, places=14)
        self.assertAlmostEqual(float(wrong), 0.0008455746387232, places=14)
        z = 1 - 2 * p
        self.assertAlmostEqual(float((1 + 15*z**8) / 16), 0.860090333670424,
                               places=14)

    def test_separators_and_decade_boundary(self):
        witnesses = mp.separators()
        self.assertLess(witnesses["AA_half_up"]["cost"], 27.85)
        self.assertLess(witnesses["B_trunc"]["error"], 4e-5)
        lower = mp.row_intervals("BA", self.paper["BA"])["half_up"]["err_lo_p"]
        self.assertAlmostEqual(float(mp.schedule("BA", Decimal(str(lower)))[0]) / 1e-8,
                               .95, places=12)

    def test_monotonicity(self):
        for seq in mp.SEQ_ORDER:
            ok, _ = mp.monotone_ok(seq)
            self.assertTrue(ok, seq)

    def test_common_p_necessary_conditions(self):
        cp = mp.common_p(self.paper)
        self.assertFalse(cp["half_up_nonempty"])
        self.assertFalse(cp["trunc_nonempty"])
        self.assertFalse(cp["p01_in_half_up"])
        self.assertFalse(cp["p01_in_trunc"])
        rows = {r["sequence"]: r for r in cp["rows"]}
        self.assertTrue(rows["A"]["half_up"]["p01_in"])
        self.assertFalse(rows["AA"]["half_up"]["nonempty"])
        self.assertFalse(rows["AAAA"]["half_up"]["nonempty"])
        self.assertFalse(rows["AAA"]["half_up"]["p01_in"])
        self.assertTrue(rows["BAAA"]["half_up"]["p01_in"])

    def test_grid_scan_findings(self):
        grid = []
        for hy in mp.grid_hypotheses():
            hits = [s for s in mp.SEQ_ORDER
                    if mp.evaluate(s, self.paper[s], hy)["passed"]]
            grid.append(dict(label=hy["label"], passed=hits, count=len(hits)))
        f = mp.findings(grid)
        self.assertEqual(f["max_hits"], 7)
        self.assertEqual(f["fixes_two_of_three"], 0)
        self.assertEqual(f["fixes_all_three"], 0)
        self.assertEqual(f["AAAA_fixable"], 0)
        self.assertEqual(f["AAA_fixable"], 1)
        self.assertEqual(f["AAA_rules"], ["error/trunc/sig/2"])
        self.assertEqual(f["AA_fixable"], 5)

    def test_only_rule_fixing_AAA(self):
        hy = dict(target="error", mode="trunc", n=2, rounder="sig",
                  label="error/trunc/sig/2")
        self.assertTrue(mp.evaluate("AAA", self.paper["AAA"], hy)["passed"])
        # The same rule does not fix AA, hence no unified rule fixes both.
        self.assertFalse(mp.evaluate("AA", self.paper["AA"], hy)["passed"])
        self.assertFalse(mp.evaluate("AAAA", self.paper["AAAA"], hy)["passed"])

    def test_rule_fixing_AA_does_not_fix_AAA(self):
        for label in ("error/half_up/sig/1", "error/trunc/sig/1"):
            tgt, mode, _, n = label.split("/")
            hy = dict(target=tgt, mode=mode, n=int(n), rounder="sig", label=label)
            self.assertTrue(mp.evaluate("AA", self.paper["AA"], hy)["passed"])
            self.assertFalse(mp.evaluate("AAA", self.paper["AAA"], hy)["passed"])


if __name__ == "__main__":
    unittest.main()
