import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_siblings as model


class SiblingJointTests(unittest.TestCase):
    def test_inclusion_exclusion_categories(self):
        got = model.categories(
            {"accept": 0.8, "first": 0.2, "second": 0.3, "either": 0.4}
        )
        for actual, expected in zip(got, [0.4, 0.2, 0.1, 0.1]):
            self.assertAlmostEqual(actual, expected, delta=1e-15)

    def test_p01_sibling_distribution_and_independent_limit(self):
        sibling, accept = model.first_pair_distribution(0.01)
        self.assertAlmostEqual(accept, 0.9056119460774468, delta=1e-12)
        self.assertAlmostEqual(sum(sibling), 1.0, delta=1e-14)
        self.assertAlmostEqual(sibling[1], sibling[2], delta=1e-14)
        self.assertAlmostEqual(sibling[3], 0.000517777762752, delta=1e-12)

        model.SECOND = model.responses()
        e = sibling[2] + sibling[3]
        independent, independent_accept = model.independent_block(e)
        factorized = [(1 - e) ** 2, e * (1 - e), e * (1 - e), e**2]
        paired, paired_accept = model.paired_block(
            factorized, [(i, i + 1) for i in range(0, 10, 2)]
        )
        self.assertAlmostEqual(paired_accept, independent_accept, delta=1e-12)
        for actual, expected in zip(paired, independent):
            self.assertAlmostEqual(actual, expected, delta=1e-12)
        self.assertAlmostEqual(
            independent[2] + independent[3], 7.87390872004271e-6, delta=1e-12
        )

        shared = model.shared_parents(factorized, model.SECOND)
        self.assertAlmostEqual(shared["accept_joint"], independent_accept**2, places=12)
        self.assertAlmostEqual(shared["covariance_of_output_error_bits"], 0, places=14)

        real = model.shared_parents(sibling, model.SECOND)
        self.assertGreater(real["accept_joint"], independent_accept**2 + 0.005)
        self.assertAlmostEqual(real["accept_joint"], 0.9865921970921876, places=12)
        self.assertGreater(real["covariance_of_output_error_bits"], 1e-6)

    def test_direct_shared_enumeration(self):
        import itertools

        table = [
            [0.6, 0.1, 0.1, 0],
            [0.1, 0, 0.4, 0.4],
            [0, 0.6, 0, 0.2],
            [0.2, 0.3, 0.1, 0],
        ]
        pair = [0.7, 0.02, 0.08, 0.2]
        got = model.shared_parents(pair, table)
        joint = [0.0] * 16
        for x, y in itertools.product(range(4), repeat=2):
            mass = math.prod(
                pair[2 * ((x >> i) & 1) + ((y >> i) & 1)] for i in range(2)
            )
            for a, b in itertools.product(range(4), repeat=2):
                joint[4 * a + b] += mass * table[x][a] * table[y][b]
        self.assertAlmostEqual(got["accept_joint"], sum(joint))
        for p, q in zip(joint, got["accepted_joint_00_01_10_11"]):
            self.assertAlmostEqual(p / sum(joint), q, places=14)
        self.assertAlmostEqual(
            got["p_both_first_outputs_wrong"],
            sum(joint[i] for i in (10, 11, 14, 15)) / sum(joint),
        )

    def test_all_perfect_pairings_count(self):
        self.assertEqual(sum(1 for _ in model.pairings(tuple(range(10)))), 945)


if __name__ == "__main__":
    unittest.main()
