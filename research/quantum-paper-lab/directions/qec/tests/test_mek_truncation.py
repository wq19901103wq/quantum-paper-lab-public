"""Tests for mek_truncation.py (uniform Taylor-truncation sweep of MEK Table I).

Independent assertions about the pre-declared grid, the exact reference model,
the two truncation styles, leading orders, display rules, exact baseline, the
AAAA cost failure, the Fig. 7 menu cross-check and artifact generation.

Pure Python 3 standard library.
"""
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_truncation as mt


class TestGridAndConstants(unittest.TestCase):
    def test_grid_size(self):
        self.assertEqual(mt.NACC_RANGE, list(range(0, 9)))
        self.assertEqual(mt.NERR_RANGE,
                         [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 20, 24, 28])
        self.assertEqual(mt.MODES, ["per_round", "whole"])
        self.assertEqual(2 * len(mt.NACC_RANGE) * len(mt.NERR_RANGE), 270)

    def test_seq_order(self):
        self.assertEqual(mt.SEQ_ORDER,
                         ["A", "B", "AA", "BA", "AAA", "BB", "BAA",
                          "AAAA", "BBA", "BAAA"])

    def test_leading_orders_predeclared(self):
        self.assertEqual(mt.leading_orders(),
                         {"A": 2, "B": 3, "AA": 4, "BA": 6, "AAA": 8, "BB": 9,
                          "BAA": 12, "AAAA": 16, "BBA": 18, "BAAA": 24})

    def test_leading_coefficients(self):
        # A error map at degree 2 is 9 p^2; B at degree 3 is 35 p^3.
        self.assertAlmostEqual(
            float(mt.per_round("A", 8, 2, p=Decimal("1e-6"))[0]),
            9e-12, places=24)
        self.assertAlmostEqual(
            float(mt.per_round("B", 8, 3, p=Decimal("1e-6"))[0]),
            35e-18, places=24)

    def test_truncated_error_zero_below_series_start(self):
        self.assertEqual(mt.per_round("A", 8, 1)[0], Decimal(0))
        self.assertGreater(mt.per_round("A", 8, 2)[0], Decimal(0))
        self.assertEqual(mt.per_round("B", 8, 2)[0], Decimal(0))
        self.assertGreater(mt.per_round("B", 8, 3)[0], Decimal(0))


class TestDisplayRules(unittest.TestCase):
    def test_display_error(self):
        self.assertEqual(mt.display_error(Decimal("0.0009337052613")),
                         Decimal("0.0009"))
        # exact multi-round A values round up to the next digit ...
        self.assertEqual(mt.display_error(Decimal("7.8739087200e-6")),
                         Decimal("0.000008"))
        self.assertEqual(mt.display_error(Decimal("2.8023015627e-18")),
                         Decimal("0.000000000000000003"))
        # ... while degree-2/3 truncated A values round to the paper digits.
        self.assertEqual(mt.display_error(Decimal("7.29e-6")),
                         Decimal("0.000007"))
        self.assertEqual(mt.display_error(Decimal("2.0589113209e-18")),
                         Decimal("0.000000000000000002"))


class TestExactReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper = mt.load_paper()
        cls.recs = {s: mt.evaluate_row(mt.exact_rec, s, None, None,
                                       cls.paper[s]) for s in mt.SEQ_ORDER}

    def test_exact_passes_seven_rows(self):
        passed = [s for s in mt.SEQ_ORDER if self.recs[s]["passed"]]
        self.assertEqual(passed, ["A", "B", "BA", "BB", "BAA", "BBA", "BAAA"])
        self.assertEqual([s for s in mt.SEQ_ORDER if not self.recs[s]["passed"]],
                         ["AA", "AAA", "AAAA"])

    def test_aaaa_cost_deviation_exceeds_tolerance(self):
        rec = self.recs["AAAA"]
        dev = abs(rec["cost"] - self.paper["AAAA"]["paper_cost"])
        self.assertGreater(dev, mt.COST_TOL)
        self.assertAlmostEqual(float(rec["cost"]), 696.6651002080, places=6)

    def test_aa_error_display_is_8e6_not_7e6(self):
        self.assertEqual(self.recs["AA"]["display"], Decimal("0.000008"))

    def test_exact_baselines_match_printed_column(self):
        expected = {"A": "B", "B": "B", "AA": "BB", "BA": "BB", "AAA": "BB",
                    "BB": "BB", "BAA": "BBB", "AAAA": "BBB", "BBA": "BBB",
                    "BAAA": "BBB"}
        for s in mt.SEQ_ORDER:
            self.assertEqual(mt.EX_BASELINE[s][0], expected[s], s)


class TestPerRoundStyle(unittest.TestCase):
    def test_err2_keeps_a_chain_error_column_only(self):
        paper = mt.load_paper()
        for s in ("A", "AA", "AAA", "AAAA"):
            rec = mt.evaluate_row(mt.per_round, s, 8, 2, paper[s])
            self.assertTrue(rec["error_ok"], s)
        # B error map is zero at degree 2, so any B-containing sequence fails.
        for s in ("B", "BA", "BB", "BAA", "BBA", "BAAA"):
            rec = mt.evaluate_row(mt.per_round, s, 8, 2, paper[s])
            self.assertEqual(rec["error"], Decimal(0), s)
            self.assertFalse(rec["error_ok"], s)

    def test_err3_gives_b_leading_error(self):
        paper = mt.load_paper()
        rec = mt.evaluate_row(mt.per_round, "B", 8, 3, paper["B"])
        self.assertTrue(rec["error_ok"])
        self.assertAlmostEqual(float(rec["error"]), 3.5e-5, places=20)

    def test_high_order_converges_to_exact(self):
        for s in mt.SEQ_ORDER:
            ep, cp = mt.per_round(s, 8, 28)
            ee, ce = mt.exact_rec(s)
            self.assertAlmostEqual(float(cp), float(ce), places=6, msg=s+" cost")
            self.assertAlmostEqual(float(ep), float(ee), delta=1e-15, msg=s+" error")


class TestWholeStyle(unittest.TestCase):
    def test_error_vanishes_below_leading_order(self):
        for seq, lead in (("AA", 4), ("BA", 6), ("AAA", 8), ("BB", 9),
                          ("BAA", 12), ("AAAA", 16), ("BBA", 18), ("BAAA", 24)):
            e0, _ = mt.whole(seq, 8, lead - 1)
            self.assertEqual(e0, Decimal(0), seq)
            e1, _ = mt.whole(seq, 8, lead)
            self.assertGreater(e1, Decimal(0), seq)

    def test_high_order_matches_exact(self):
        for s in mt.SEQ_ORDER:
            ew, cw = mt.whole(s, 8, 28)
            ee, ce = mt.exact_rec(s)
            self.assertAlmostEqual(float(cw), float(ce), places=4, msg=s+" cost")
            self.assertAlmostEqual(float(ew), float(ee), delta=1e-12, msg=s+" error")

    def test_whole_minus_per_round_small_at_high_order(self):
        for s in mt.SEQ_ORDER:
            er, cr = mt.per_round(s, 8, 28)
            ew, cw = mt.whole(s, 8, 28)
            self.assertAlmostEqual(float(cw), float(cr), places=4, msg=s+" cost")
            self.assertAlmostEqual(float(ew), float(er), delta=1e-12, msg=s+" error")


class TestGridSummary(unittest.TestCase):
    def test_no_scheme_passes_all_ten_rows(self):
        paper = mt.load_paper()
        best = {"per_round": 0, "whole": 0}
        for mode in mt.MODES:
            fn = mt.scheme_fn(mode)
            for na in mt.NACC_RANGE:
                for ne in mt.NERR_RANGE:
                    recs = {s: mt.evaluate_row(fn, s, na, ne, paper[s])
                            for s in mt.SEQ_ORDER}
                    n = sum(recs[s]["passed"] for s in mt.SEQ_ORDER)
                    best[mode] = max(best[mode], n)
        self.assertEqual(best["per_round"], 7)
        self.assertEqual(best["whole"], 7)
        self.assertLess(best["per_round"], 10)
        self.assertLess(best["whole"], 10)

    def test_aaaa_cost_never_within_tolerance(self):
        paper = mt.load_paper()
        target = paper["AAAA"]["paper_cost"]
        devs = [abs(mt.scheme_fn(mode)("AAAA", na, ne)[1] - target)
                for mode in mt.MODES for na in mt.NACC_RANGE for ne in mt.NERR_RANGE]
        self.assertGreater(min(devs), mt.COST_TOL)


class TestFig7Crosscheck(unittest.TestCase):
    def test_exact_reproduces_fig7_menu(self):
        fig_cost, fig_err = mt.load_fig7()
        rec = mt.fig7_crosscheck(mt.exact_rec, None, None, fig_cost, fig_err)
        self.assertEqual((rec["cost_pass"], rec["cost_total"]), (15, 15))
        self.assertEqual((rec["error_pass"], rec["error_total"]), (13, 13))

    def test_per_round_err2_loses_fig7_error_boundaries(self):
        fig_cost, fig_err = mt.load_fig7()
        rec = mt.fig7_crosscheck(mt.per_round, 8, 2, fig_cost, fig_err)
        self.assertEqual((rec["cost_pass"], rec["cost_total"]), (15, 15))
        self.assertLess(rec["error_pass"], 13)


class TestArtifacts(unittest.TestCase):
    def test_main_writes_metrics_and_comparison(self):
        import sys
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            old = sys.argv[:]
            sys.argv = ["mek_truncation", "--output", str(out)]
            try:
                mt.main()
            finally:
                sys.argv = old
            self.assertTrue(out.exists())
            metrics = json.loads(out.read_text())
            self.assertEqual(metrics["protocol"]["grid"]["count"], 270)
            comp = out.parent / "comparison.csv"
            self.assertTrue(comp.exists())
            with open(comp) as stream:
                lines = sum(1 for _ in stream) - 1
            self.assertEqual(lines, 2710)  # 10 reference + 270 x 10 rows


if __name__ == "__main__":
    unittest.main()