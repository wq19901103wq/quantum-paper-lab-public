import sys
import unittest
from pathlib import Path
from decimal import Decimal as D

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_table_print as f


class PrintedTableTests(unittest.TestCase):
    def test_coverage(self):
        rows = f.calculate()
        self.assertEqual(len({(r["table"], r["code"], r["level"]) for r in rows}), 40)
        self.assertEqual(sum("(" in r["printed"] for r in rows), 21)
        self.assertEqual(
            [r["printed"] for r in rows if r["level"] == "infinity"],
            ["6.299(6)", "6.270(3)", "10.951", "10.963"],
        )
        self.assertTrue(
            all("primary_pass" not in r for r in rows if r["level"] == "infinity")
        )
        result = f.summarize(rows)
        for key, n, passed in [
            ("all_compared", 36, 24),
            ("finite", 32, 21),
            ("sampled", 18, 10),
            ("unoptimized", 4, 3),
            ("finite_parentheses", 19, 11),
        ]:
            self.assertEqual(result[key], dict(count=n, passed=passed))

    def test_one_missing_label(self):
        rows = f.calculate()
        self.assertEqual(
            f.summarize(rows)["corrections"],
            [
                dict(
                    table="IV",
                    level="3",
                    code="steane",
                    archived_label="10.960",
                    printed="10.960(0)",
                )
            ],
        )
        (r,) = [r for r in rows if r.get("truncated_overlap") is False]
        self.assertEqual(r["printed"], "10.960(0)")
        self.assertTrue(r["primary_pass"])
        self.assertLess(r["interval_high_pct"], D("10.9600"))
        self.assertGreater(r["interval_low_pct"], D("10.95995"))
        self.assertEqual(sum(r.get("rounded_overlap", False) for r in rows), 19)

    def test_half_open_interval(self):
        c = D("6.2696")
        self.assertTrue(f.overlap(c, c, c, True))
        self.assertFalse(f.overlap(c + D("0.0001"), c + D("0.0002"), c, True))
        self.assertTrue(f.overlap(c - D("0.0001"), c - D("0.00005"), c, False))

    def test_primary_margins(self):
        for r in f.calculate():
            if r.get("method") == "sampling":
                self.assertEqual(
                    r["primary_pass"],
                    max(abs(r["delta_pp"]), 3 * r["se_pp"]) <= D(".0005"),
                )
