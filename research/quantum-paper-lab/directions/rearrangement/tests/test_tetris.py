"""三个必要用例覆盖并行位移、两种失败原因和未选原子的记录。

先设置 TETRIS_UPSTREAM 为固定上游 checkout，再使用本方向 .venv-rl 运行。
测试直接调用上游核心；不复制或模拟一套 Tetris 实现。
"""
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from tetris import evaluate_tetris, load_core


class TetrisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """上游目录由环境变量指定，缺失时明确报错，避免无声跳过算法测试。"""
        cls.core = load_core(os.environ['TETRIS_UPSTREAM'])

    def test_parallel_metric_and_replay(self):
        """两行各水平移动 1 格，两列各纵向移动 1 格，总并行位移为 4。"""
        measured, plan = evaluate_tetris(self.core,
            [(0, 0), (0, 3), (1, 0), (1, 3)], [(1, 1), (1, 2), (2, 1), (2, 2)])
        self.assertEqual(measured['parallel_displacements'], 4)
        self.assertEqual((measured['row_batches'], measured['column_batches']), (2, 2))
        self.assertEqual(plan['final_selected_sites'], [(1, 1), (1, 2), (2, 1), (2, 2)])

    def test_shortage_and_distribution_failure(self):
        """数量不足与总数足够但单行无法供应多个目标行，必须分开保留。"""
        targets = [(0, 0), (1, 0)]
        shortage, _ = evaluate_tetris(self.core, [(0, 0)], targets)
        distribution, _ = evaluate_tetris(self.core, [(0, 0), (0, 1)], targets)
        self.assertEqual(shortage['status'], 'insufficient_atoms')
        self.assertEqual(distribution['status'], 'postselection_failed')

    def test_surplus_and_zero_displacement(self):
        """多余原子单独列出；仅选中原子无需搬运时，位移和实际批次均为 0。"""
        measured, plan = evaluate_tetris(self.core, [(0, 0), (0, 2), (1, 1)], [(0, 0)])
        self.assertEqual(plan['ignored_source_sites'], [(0, 2), (1, 1)])
        self.assertEqual(measured['ignored_atoms'], 2)
        self.assertEqual(measured['parallel_displacements'], 0)
        self.assertEqual(measured['moving_batches'], 0)
        self.assertEqual(measured['plan_batches'], 2)


if __name__ == '__main__':
    unittest.main()
