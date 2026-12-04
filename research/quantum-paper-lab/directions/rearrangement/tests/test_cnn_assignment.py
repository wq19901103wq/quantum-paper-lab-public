"""三个手算/结构用例覆盖编码往返、最优标签与网络输出形状，不训练。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from cnn_assignment import (AssignmentCNN, decode_digits, digit_count,
                            encode_digits, input_grid, make_sample,
                            optimal_labels, position_stats, summarize,
                            target_block)


class CnnAssignmentTests(unittest.TestCase):
    def test_digit_encoding_roundtrip(self):
        """编码-解码往返一致；位数按论文（10×10 两位，更大三位）。"""
        for n in (10, 13):
            rng = np.random.default_rng(0)
            labels = rng.integers(0, n * n, size=n * n)
            labels[::3] = 0  # 空格标签为 0
            encoded = encode_digits(labels, n)
            self.assertEqual(encoded.shape, (digit_count(n), n * n))
            self.assertTrue(np.array_equal(decode_digits(encoded, n), labels))

    def test_optimal_labels_bijection_and_cost(self):
        """标签是原子→目标的双射；小例手算最优与 SciPy 一致。"""
        n, m = 5, 3
        block = target_block(n, m)
        rng = np.random.default_rng(1)
        atoms = np.sort(rng.choice(n * n, size=m * m, replace=False))
        labels = optimal_labels(n, m, atoms)
        filled = labels[atoms]
        self.assertEqual(len(set(filled)), m * m)  # 双射且全部填满
        self.assertTrue(all(block.ravel()[t] for t in filled))
        # 两个原子两个空位：把原子放到最近的两个目标格，代价应最小。
        n2, m2 = 4, 2
        atoms2 = np.array([0, 15])
        labels2 = optimal_labels(n2, m2, atoms2)
        coords = lambda i: (i // n2, i % n2)
        cost = sum((coords(a)[0] - coords(t)[0]) ** 2
                   + (coords(a)[1] - coords(t)[1]) ** 2
                   for a, t in zip(atoms2, labels2[atoms2]))
        block2 = target_block(n2, m2)
        targets2 = np.argwhere(block2.ravel()).ravel()
        from itertools import permutations
        best = min(sum((coords(a)[0] - coords(t)[0]) ** 2
                       + (coords(a)[1] - coords(t)[1]) ** 2
                       for a, t in zip(atoms2, perm))
                   for perm in permutations(targets2, len(atoms2)))
        self.assertEqual(cost, best)

    def test_model_output_shape_and_stats(self):
        """未训练网络的输出形状与统计口径（分母只含原子格）。"""
        n = 10
        model = AssignmentCNN(n)
        out = model(torch_zeros := __import__('torch').zeros(2, 1, n, n))
        self.assertEqual(tuple(out.shape), (2, digit_count(n) * n * n))
        true = np.zeros((2, n * n), dtype=int)
        true[:, [0, 3]] = [5, 7]
        mask = np.zeros((2, n * n), dtype=bool)
        mask[:, [0, 3]] = True
        pred = true.copy()
        pred[0, 0] = 6  # 第一个样本错一个原子
        overall, per_sample = position_stats(pred, true, mask)
        self.assertAlmostEqual(overall, 0.75)
        np.testing.assert_allclose(per_sample, [0.5, 1.0])
        summary = summarize(per_sample)
        self.assertEqual(summary['defect_free'], 50.0)
        self.assertEqual(summary['ge98'], 50.0)


if __name__ == '__main__':
    unittest.main()
