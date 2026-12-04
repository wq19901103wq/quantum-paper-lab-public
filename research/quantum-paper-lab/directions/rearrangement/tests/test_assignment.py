"""只核对匹配的关键数学结果：原文反例、两级最优、零距离与原子不足。"""
import itertools
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from assignment import solve_assignment


class AssignmentTests(unittest.TestCase):
    def test_paper_counterexample(self):
        """正文 p.27487：平方和最优 182，minimax 最优最长距离 10、平方和 200。"""
        atoms, targets = [[0, 0], [1, 0]], [[1, 10], [10, 0]]
        summed = solve_assignment(atoms, targets, 'sqeuclidean')
        mmh = solve_assignment(atoms, targets, 'mmh')
        self.assertEqual(summed['objective'], 182.)
        self.assertAlmostEqual(summed['max_distance'], np.sqrt(101))
        self.assertEqual((mmh['bottleneck_distance'], mmh['objective']), (10., 200.))

    def test_lexicographic_optimum_by_enumeration(self):
        """独立穷举两点/三点方阵与多余原子矩阵；不只检查第一级阈值。"""
        rng = np.random.default_rng(901)
        examples = [(np.array([[0, 0], [1, 0]]), np.array([[0, 0], [1, 0]]))]
        examples += [(rng.random((atoms, 2)), rng.random((targets, 2)))
                     for atoms, targets in ((3, 3), (4, 3), (4, 2)) for _ in range(3)]
        for atoms, targets in examples:
            with self.subTest(atoms=len(atoms), targets=len(targets)):
                values = []
                for indices in itertools.permutations(range(len(atoms)), len(targets)):
                    squared = np.sum((targets - atoms[list(indices)]) ** 2, axis=1)
                    values.append((float(squared.max()), float(squared.sum())))
                expected = min(values)
                result = solve_assignment(atoms, targets, 'mmh')
                np.testing.assert_allclose((result['max_distance'] ** 2, result['objective']), expected)
                self.assertEqual(len({tuple(p['source']) for p in result['assignments']}), len(targets))
                self.assertEqual(len(result['assignments']), len(targets))

    def test_shortage_and_empty_targets(self):
        """缺原子不返回伪成功；无目标时四种方法返回空分配、零费用。"""
        for method in ('cityblock', 'euclidean', 'sqeuclidean', 'mmh'):
            result = solve_assignment([[0, 0]], [[0, 0], [1, 1]], method)
            self.assertEqual(result, dict(status='insufficient_atoms', assignments=[]))
            empty = solve_assignment([[0, 0]], np.empty((0, 2)), method)
            self.assertEqual((empty['objective'], empty['max_distance']), (0., 0.))


if __name__ == '__main__':
    unittest.main()
