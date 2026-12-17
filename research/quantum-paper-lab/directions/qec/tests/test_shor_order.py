import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_order as so


class ShorOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = so.calculate()

    def test_right_edge_matches_caption_order(self):
        result = self.result
        self.assertEqual(
            result["right_edge"]["analytic_top_to_bottom"], list(range(1, 8))
        )
        rates = [row["rate"] for row in result["right_edge"]["curves"]]
        self.assertTrue(all(a > b for a, b in zip(rates, rates[1:])))

    def test_crossings_are_visible_and_refined(self):
        result = self.result
        crossings = result["pairwise_crossings"]
        self.assertEqual(len(crossings), 16)
        start = result["first_visible_f"]
        self.assertTrue(
            all(so.single_rate(k, start - 1e-10) < so.Y_LO for k in range(1, 8))
        )
        self.assertGreater(so.single_rate(5, start + 1e-10), so.Y_LO)
        for row in crossings:
            self.assertTrue(so.F_LO <= row["f"] <= so.F_HI)
            self.assertTrue(so.Y_LO <= row["yield_rate"] <= so.Y_HI)

            def gap(f):
                return so.single_rate(row["k_a"], f) - so.single_rate(row["k_b"], f)

            self.assertLess(gap(row["f"] - 1e-10) * gap(row["f"] + 1e-10), 0)
        self.assertEqual(
            [(r["k_left"], r["k_right"]) for r in result["top_envelope_switches"]],
            [(5, 3), (3, 1)],
        )

    def test_digitized_dashes_are_not_joined(self):
        crossings, intervals = so.digitized()
        self.assertTrue(all(r["k_a"] % 2 and r["k_b"] % 2 for r in crossings))
        by_x = {row["x"]: row for row in intervals}
        self.assertEqual(by_x[2031]["top_to_bottom"], list(range(1, 8)))
        self.assertFalse(by_x[2031]["uncertain_pairs"])
        self.assertEqual(by_x[2033]["top_to_bottom"], [1, 3, 5, 7])
        with so.ARCHIVE.open() as stream:
            sampled = {(int(r["k"]), float(r["x"])) for r in so.csv.DictReader(stream)}
        for x, row in by_x.items():
            for k in (2, 4, 6):
                self.assertEqual(k in row["top_to_bottom"], (k, x) in sampled)


if __name__ == "__main__":
    unittest.main()
