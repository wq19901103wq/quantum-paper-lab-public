import importlib.util
from pathlib import Path
import random
import unittest

spec = importlib.util.spec_from_file_location(
    "joint", Path(__file__).resolve().parents[1] / "scripts/rlions_joint.py"
)
joint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(joint)


class JointTests(unittest.TestCase):
    def test_problem_stratification_and_shared_gap(self):
        pp = [
            {"denominator": 1, "pair_count": {"0": 1}},
            {"denominator": 1, "pair_count": {"4": 1}},
        ]
        counts, total = joint.sample_row(joint.prepare(pp), random.Random(1))
        self.assertEqual(counts, [50, 0, 0, 50])
        self.assertEqual(total, 200)
        mean, cov = joint.moments(pp)
        self.assertEqual(mean, [50, 0, 0, 200])
        self.assertEqual(cov, [[0.0] * 4 for _ in range(4)])

    def test_integer_inverse_cdf_boundaries(self):
        class Rng:
            def __init__(self):
                self.values = iter([0, 1, 2, 3, 4])

            def randrange(self, den):
                assert den == 5
                return next(self.values)

        pp = [{"denominator": 5, "pair_count": {"0": 2, "3": 3}}]
        self.assertEqual(
            joint.sample_row(joint.prepare(pp), Rng(), 5), ([2, 0, 0, 3], 9)
        )

    def test_covariance_keeps_gap_dependence(self):
        pp = [{"denominator": 2, "pair_count": {"0": 1, "4": 1}}]
        mean, cov = joint.moments(pp, 1)
        self.assertEqual(mean, [0.5, 0, 0, 2])
        self.assertEqual(cov[0][3], -1)
        self.assertEqual(cov[3][3], 4)

    def test_inverse_and_singular(self):
        a = [[2 if i == j else 0 for j in range(4)] for i in range(4)]
        self.assertAlmostEqual(joint.quadratic([1] * 4, joint.inverse(a)), 2)
        with self.assertRaises(ValueError):
            joint.inverse([[1] * 4 for _ in range(4)])

    def test_bad_histogram(self):
        with self.assertRaises(ValueError):
            joint.moments([{"denominator": 2, "pair_count": {"0": 1}}])


if __name__ == "__main__":
    unittest.main()
