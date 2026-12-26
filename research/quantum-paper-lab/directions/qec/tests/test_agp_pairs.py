import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import agp_pairs as g


class AgpPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alpha, cls.weights = g.cnot()
        cls.beta, cls.detail = g.auxiliary()

    def test_outputs(self):
        zero = g.old.ZERO
        for i, j, u, v, expected in [(284, 285, 1, 1, True), (0, 285, 1, 2, False)]:
            a, b = g.old.trace(i, 1, u), g.old.trace(j, 1, v)
            self.assertEqual(a[0], b[0])
            self.assertEqual(any(g.bad(a, b)), expected)
            self.assertEqual(g.old.fails(a, b), expected)
            self.assertNotEqual(g.old.output_bad(zero, zero, a, b), expected)

    def test_cnot_weights(self):
        self.assertEqual(self.alpha, list(map(list, g.old.PAPER_ALPHA)))
        self.assertEqual(g.total(self.alpha, 2), 22701)
        for observed, expected in zip(self.weights[-1], g.old.PAPER_ALPHA_DEPOL):
            self.assertEqual(tuple(round(n / 225, 1) for n in observed), expected)
        self.assertAlmostEqual(g.total(self.weights[0]) / 225, 2800.9422222223293)
        self.assertEqual(round(g.total(self.weights[-1], 2) / 225), 3880)

    def test_preparation(self):
        self.assertEqual(g.Counter(k for k, *_ in g.cat()[:36]), {1: 12, 2: 7, 3: 7, 4: 1, 6: 1, 7: 8})
        self.assertEqual(self.detail["locations"], 521)
        self.assertEqual(sum(self.detail["partitions"].values()), 135460)
        self.assertEqual(
            [g.total(self.detail[k]) for k in ("final_ec", "across", "last_cat")], [545, 1764, 21]
        )
        self.assertEqual(self.beta, list(map(list, g.PAPER_BETA)))
        self.assertEqual(g.total(self.beta), 2330)

    def test_cat_state(self):
        self.assertEqual(g.weight(85, 102), 0)
        self.assertEqual(g.weight(1, 2), 2)
        self.assertEqual(g.quotient(127), 0)
        self.assertTrue(g.harmful(7, 0))
        self.assertFalse(g.harmful(g.quotient(127), 0))
        self.assertEqual(self.detail["last_cat_without_quotient"], 65)
        self.assertEqual(
            {(r["x"], r["z"]) for r in self.detail["last_cat_witnesses"]}, {(7, 0), (97, 0)}
        )
        for row in g.projection():
            self.assertLess(row["wrong"], 1e-24)
            self.assertAlmostEqual(row["same"], 0.25 if row["x"] in (7, 97) else 1.0)

    def test_bounds(self):
        rows = g.thresholds(self.alpha, self.weights[-1], self.beta)
        self.assertEqual(rows[2]["locations"], 521)
        self.assertIsNone(rows[2]["paper_rate"])
        self.assertLess(rows[2]["second"], rows[0]["second"])
        self.assertLess(2.73e-5, rows[0]["rate"])
        self.assertLess(rows[0]["rate"], 2.739e-5)
        for i in (0, 2):
            self.assertTrue(g.direct_bound(rows[i], "0.00002739")["contracts"])
        self.assertFalse(g.direct_bound(rows[0], "0.0000275")["contracts"])
        self.assertEqual(sum(r["old_rate_match"] is True for r in rows), 1)
        self.assertEqual(sum(r["printed_matches"] is True for r in rows), 4)
