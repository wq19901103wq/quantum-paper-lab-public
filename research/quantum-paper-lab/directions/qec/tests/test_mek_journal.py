"""Cross-check publisher paths, selection rules, and the printed CZ wires."""
from decimal import Decimal, localcontext
import itertools
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mek_journal as j
from test_mek_compare import exact


class TestJournal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads((j.DATA/"source.json").read_text())
        cls.ref = json.loads((j.mek.DATA/"reference.json").read_text())
        cls.metrics, cls.rows = j.simulate(cls.source, cls.ref)

    def test_figures(self):
        self.assertTrue(self.metrics["coefficients_match"])
        for k, n in (("5", 1085), ("6", 553), ("7_dx_pt", 13), ("7_dy_pt", 15)):
            r = self.metrics["figures"][k]
            self.assertEqual((r["passed"], r["n"]), (n, n))
        for k, target in (("A", .089), ("B", .141)):
            self.assertAlmostEqual(self.metrics["thresholds"][k], target, delta=.0005)
        self.assertEqual(len(self.metrics["cheaper_segments"]), 6)
        self.assertEqual(self.metrics["example_1e_5"]["all"]["sequence"], "AA")
        self.assertEqual(self.metrics["example_1e_5"]["pure"]["sequence"], "BB")

    def test_curve_slices(self):
        for r in self.rows:
            self.assertLess(r["fig6_min"], r["error"])
            self.assertGreater(r["fig6_max"], r["error"])
            self.assertLessEqual(r["xy_min"], r["fig6_min"])
            self.assertGreaterEqual(r["xy_max"], r["fig6_max"])
        for k in ("fig6_disjoint", "fig6_disjoint_xy"):
            self.assertEqual(self.metrics[k], ["AA", "AAAA"])
        with self.assertRaises(ValueError):
            j.section(self.ref["regionplot"]["BAAA"], .0001)

    def test_decimal_selection_and_table(self):
        # Reuse the independent closed forms, including the smallest five-B errors.
        with localcontext() as ctx:
            ctx.prec = 450
            paths = {"".join(s): exact(s) for n in range(6) for s in itertools.product("AB", repeat=n)}
            failures = {}
            for row in self.rows:
                label = row["sequence"]
                q, c = paths[label]
                self.assertTrue(math.isclose(row["error"], float(q), rel_tol=1e-12))
                self.assertTrue(math.isclose(row["cost"], float(c), rel_tol=1e-12))
                target = Decimal(str(row["paper_error"]))
                pure = min((s for s in paths if "A" not in s and paths[s][0] <= q), key=len)
                failed = []
                if Decimal(format(q, ".0e")) != target:
                    failed.append("error")
                if abs(c-Decimal(str(row["paper_cost"]))) > Decimal(".05"):
                    failed.append("cost")
                if abs(paths[pure][1]/c-Decimal(str(row["paper_factor"]))) > Decimal(".05"):
                    failed.append("factor")
                if failed:
                    failures[label] = failed
                chosen = self.metrics["printed_targets"][label]
                for k, seqs in (("all", paths), ("listed", ["", *self.source["table"]]),
                                ("pure", ["B"*n for n in range(6)])):
                    valid = [s for s in seqs if paths[s][0] <= target]
                    best = min(valid, key=lambda s: paths[s][1], default=None)
                    self.assertEqual(best, chosen[k] and chosen[k]["sequence"])
                    if best:
                        self.assertLess(paths[best][1], 5**6)
            self.assertEqual(failures, self.metrics["table_failed"])
            self.assertEqual(self.metrics["table_failed"],
                             {"AA": ["error"], "AAA": ["error"], "AAAA": ["error", "cost"]})
            self.assertEqual(self.metrics["table_cells_passed"], 26)
            self.assertIsNone(self.metrics["printed_targets"]["BAAA"]["listed"])

    def test_cz_endpoint_changes_the_map(self):
        r = self.metrics["appendix_U_Kplus_Kminus"]
        self.assertLess(max(r["1-2"]), 1e-12)
        for key in ("2-3", "3-4"):
            for value, expected in zip(r[key], [math.sqrt(2), 1/math.sqrt(2), 1/math.sqrt(2)]):
                self.assertAlmostEqual(value, expected, delta=1e-12)
        # Sensitivity only. The source coordinate is never changed in the comparison.
        columns = [c[:] for c in self.source["cz_columns"]]
        columns[1][-1] = columns[3][-1]
        self.assertLess(max(map(max, j.check_circuits(columns).values())), 1e-12)


if __name__ == "__main__":
    unittest.main()
