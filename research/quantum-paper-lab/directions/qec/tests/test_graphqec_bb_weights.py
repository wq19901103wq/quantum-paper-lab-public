import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bb_weights as bb


class BBWeightTests(unittest.TestCase):
    def setUp(self):
        self.groups = bb.load(Path("results/graphqec-d5-20261216/threshold-inputs.csv"))

    def test_fixed_published_selection(self):
        self.assertEqual(len(self.groups["BPOSD", 72]), 14)
        self.assertEqual(len(self.groups["BPOSD", 144]), 14)
        self.assertEqual(len(self.groups["GraphQEC", 72]), 14)
        self.assertEqual(len(self.groups["GraphQEC", 144]), 11)
        self.assertTrue(all(p["p"] <= 0.0075 for g in self.groups.values() for p in g))

    def test_equal_weight_reproduces_unweighted_fit(self):
        expected = {"BPOSD": 0.007875737255286019, "GraphQEC": 0.007329306711917078}
        for method, value in expected.items():
            low, high = (self.groups[(method, n)] for n in (72, 144))
            self.assertAlmostEqual(bb.threshold(low, high, "equal"), value, places=9)

    def test_inverse_variance_and_shots(self):
        result = bb.analyze(self.groups)
        self.assertAlmostEqual(
            result["delta_inverse_variance"]["BPOSD"]["threshold"],
            0.007702420,
            places=9,
        )
        self.assertAlmostEqual(
            result["shots"]["GraphQEC"]["threshold"], 0.004592104, places=9
        )
        self.assertAlmostEqual(
            result["errors"]["BPOSD"]["threshold"], 0.007718169, places=9
        )
        with self.assertRaises(ValueError):
            bb.fit(self.groups["GraphQEC", 144], "unknown")

    def test_four_weights_and_two_paper_targets(self):
        result = bb.analyze(self.groups)
        self.assertEqual(set(result), set(bb.METHODS))
        self.assertTrue(all(set(row) == set(bb.PAPER) for row in result.values()))
        self.assertEqual(
            sum(x["within_tolerance"] for row in result.values() for x in row.values()),
            0,
        )


if __name__ == "__main__":
    unittest.main()
