import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_joint_law as smith


class JointLawTests(unittest.TestCase):
    def test_every_branch_matches_for_odd_and_even_lengths(self):
        for probabilities in smith.CHANNELS.values():
            self.assertAlmostEqual(math.fsum(probabilities), 1.0)
            for m in smith.LENGTHS:
                enumerated, formula = smith.distribution(m, probabilities)
                self.assertEqual(len(formula), 2 ** (m + 1))
                self.assertEqual(set(enumerated), set(formula))
                for key in formula:
                    self.assertAlmostEqual(enumerated[key], formula[key], delta=2e-15)

    def test_weight_merged_polynomial_matches_string_sum(self):
        i, x, y, z = smith.CHANNELS["independent_xz"]
        self.assertAlmostEqual(i * y, x * z)
        for m in smith.LENGTHS:
            self.assertGreaterEqual(smith.coefficients(m), 2 ** (m + 1))
            for p in smith.CHANNELS.values():
                got, formula = smith.distribution(m, p)
                self.assertAlmostEqual(
                    smith.coherent(got, m),
                    smith.coherent(formula, m, True),
                    delta=2e-15,
                )
                if m == 1:
                    self.assertAlmostEqual(
                        smith.coherent(got, m), 1 - smith.shannon_entropy(p)
                    )

    def test_zero_probability_branches(self):
        got, formula = smith.distribution(4, (1.0, 0.0, 0.0, 0.0))
        self.assertEqual(sum(value == 0 for value in formula.values()), 31)
        self.assertEqual(sum(value == 0 for value in got.values()), 31)
        self.assertAlmostEqual(math.fsum(got.values()), 1.0)


if __name__ == "__main__":
    unittest.main()
