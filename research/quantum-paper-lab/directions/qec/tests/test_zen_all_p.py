import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_all_p as z


class ContinuousBoundTests(unittest.TestCase):
    def test_bernstein_detects_interior_positive_counterexample(self):
        result = z.certify(
            [Fraction(-1, 16), Fraction(1), Fraction(-1)], Fraction(0), Fraction(1)
        )
        self.assertIn("counterexample_p", result)

    def test_equality_does_not_prove_strict_bound(self):
        self.assertIn("counterexample_p", z.certify([0, -1]))
        with self.assertRaises(ValueError):
            z._bound(((0, 1, 1), (0, 0, 1)))

    def test_all_archived_candidate_classes_certified(self):
        result = z.run()
        self.assertEqual(result["candidate_classes"], 73)
        self.assertTrue(result["candidate_all_certified"])
        self.assertTrue(result["printed_result"]["certifies_below_15_05"])
        self.assertTrue(all(r["certifies_below_15_05"] for r in result["results"]))


if __name__ == "__main__":
    unittest.main()
