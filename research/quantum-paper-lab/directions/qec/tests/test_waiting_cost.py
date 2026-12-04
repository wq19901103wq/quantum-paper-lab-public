"""科学边界：通道穷举、零代价与共同截止的公平性。"""
import itertools
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from waiting_cost import break_even, channel, paired_reduction, risk


class WaitingCostTest(unittest.TestCase):
    def test_exhaustive_two_intervals(self):
        # 独立枚举初始错误、两次翻转、两次丢失，不使用合成公式求真值。
        initial, flip, loss = 0.2, 0.13, 0.07
        expected = 0.0
        for bits in itertools.product((0, 1), repeat=5):
            weight = 1.0
            for bit, probability in zip(bits, (initial, flip, flip, loss, loss)):
                weight *= probability if bit else 1-probability
            e, x1, x2, l1, l2 = bits
            expected += weight * bool(l1 or l2 or (e ^ x1 ^ x2))
        q, cumulative_loss = channel(flip, loss, 2)
        self.assertAlmostEqual(risk(initial, q, cumulative_loss)[1], expected)

    def test_zero_hold_has_no_extra_cost(self):
        a = np.array([0., 0., 1., 1.])
        q, loss = channel(0.1, 0.1, 0)
        np.testing.assert_array_equal(risk(a, q, loss)[1], a)

    def test_common_deadline_scales_paired_difference(self):
        a = np.array([1., 0., 1., 1., 0.])
        b = np.array([0., 1., 0., 1., 0.])
        q, loss = 0.1, 0.03
        factor = (1-loss)*(1-2*q)
        before = paired_reduction(a, b)
        after = paired_reduction(risk(a, q, loss)[1], risk(b, q, loss)[1])
        np.testing.assert_allclose(after['normal95'], factor*np.array(before['normal95']))
        self.assertAlmostEqual(after['mean'], factor*before['mean'])
        self.assertEqual(risk(0.1, 0.5, 0)[1], 0.5)
        self.assertEqual(risk(0.1, 0.1, 1)[1], 1.0)

    def test_break_even_and_harmful_seed(self):
        a, b = 0.015, 0.014
        limit = break_even(a, b)
        self.assertAlmostEqual(risk(b, limit['flip_probability'], 0)[1], a)
        self.assertAlmostEqual(risk(b, 0, limit['loss_probability'])[1], a)
        self.assertLess(break_even(b, a)['flip_probability'], 0)


if __name__ == "__main__":
    unittest.main()
