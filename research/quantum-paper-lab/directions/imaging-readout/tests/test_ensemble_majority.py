import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ensemble_majority import simultaneous, win_bounds


class MajorityTest(unittest.TestCase):
    def test_strict_zero_and_majority_boundary(self):
        lower = np.array([[-1] * 21 + [0] * 19, [-1] * 20 + [0] * 20])
        upper = np.array([[-.1] * 20 + [0] * 20, [-.1] * 20 + [0] * 20])
        np.testing.assert_array_equal(win_bounds(lower, upper), [[20, 21], [20, 20]])

    def test_identical_groups_share_bootstrap_weights(self):
        mse = np.array([[[[1., 2., 3., 6.], [1.2, 1.9, 2.8, 5.5]]]])
        single_group = simultaneous(mse, repeats=500)
        shared_groups = simultaneous(np.repeat(mse, 4, axis=0), repeats=500)
        self.assertEqual(single_group[-1], shared_groups[-1])
        for one, shared in zip(single_group[:3], shared_groups[:3]):
            np.testing.assert_allclose(np.repeat(one, 4, axis=0), shared)

    def test_scrambling_pairing_changes_uncertainty_not_point_estimate(self):
        mse = np.array([[[[1., 2., 3., 6.], [1.2, 1.9, 2.8, 5.5]]]])
        scrambled = mse.copy()
        scrambled[0, 0, 1] = mse[0, 0, 1, ::-1]
        low, high, se, _ = simultaneous(mse, repeats=500)
        other_low, other_high, other_se, _ = simultaneous(scrambled, repeats=500)
        np.testing.assert_allclose(low + high, other_low + other_high)
        self.assertGreater(other_se.item(), 10 * se.item())


if __name__ == "__main__":
    unittest.main()
