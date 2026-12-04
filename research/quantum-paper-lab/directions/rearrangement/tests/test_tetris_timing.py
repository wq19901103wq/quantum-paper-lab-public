"""三个手算场景覆盖时间换算、常数覆盖与无移动分母，不依赖上游。"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from tetris_timing import (batch_travel_seconds, case_timing, sequential_serial_seconds,
                           starting_overhead_seconds, total_time_seconds)


def case(moves, assignments, reservoir_rows=2, targets=None):
    """构造一个已规划归档输入；没有模拟或复制 Tetris 规划器。"""
    return dict(reservoir_side=reservoir_rows,
        target_sites=targets if targets is not None else [[0, 0]],
        sequential_assignments=assignments,
        tetris_plan=dict(moves=moves))


def move(sources, targets, kind='row'):
    return dict(kind=kind, source_sites=sources, target_sites=targets)


class TetrisTimingTests(unittest.TestCase):
    def test_travel_sum_and_moving_count(self):
        """运动段为各批最大位移之和；零位移批次不计入移动批次数。"""
        moves = [move([[0, 0], [0, 1]], [[0, 2], [0, 1]]),   # 最大位移 2 格
                 move([[0, 2]], [[0, 2]], kind='column')]    # 零位移
        travel, moving = batch_travel_seconds(moves)
        self.assertAlmostEqual(travel, 60e-6)
        self.assertEqual(moving, 1)

    def test_paper_constants_and_overrides(self):
        """默认常数为原文 §III 值；覆盖常数须原样进入总时间。"""
        overhead = starting_overhead_seconds(2)
        self.assertAlmostEqual(overhead, (835. + 2 * 3 * 37.1) / 1e6)
        sequential, moved = sequential_serial_seconds(
            [dict(source=[0, 0], target=[0, 1], cost=3.),
             dict(source=[0, 1], target=[0, 1], cost=0.)])
        self.assertAlmostEqual(sequential, 90e-6)
        self.assertEqual(moved, 1)
        total = total_time_seconds(60e-6, 3, overhead)
        self.assertAlmostEqual(total, 60e-6 + 105e-6 + overhead)
        fast = total_time_seconds(60e-6, 3, overhead, transfer_us=10.)
        self.assertAlmostEqual(fast, 60e-6 + 30e-6 + overhead)

    def test_case_timing_and_zero_denominator(self):
        """speedup 分母为 0 时记 None；各时间字段同口径可复算。"""
        timed = case_timing(case([move([[0, 0]], [[0, 2]])],
                                 [dict(source=[0, 0], target=[0, 1], cost=4.)],
                                 reservoir_rows=1, targets=[[0, 2]]))
        self.assertAlmostEqual(timed['tetris_travel_s'], 60e-6)
        self.assertAlmostEqual(timed['sequential_serial_s'], 120e-6)
        self.assertAlmostEqual(timed['speedup_travel'], 2.)
        # 顺序总时间口径：运动段 + 一次 35 μs 转移 + 与 Tetris 相同的起始开销。
        expected_total = (120e-6 + 35e-6 + timed['starting_overhead_s'])
        self.assertAlmostEqual(timed['sequential_total_est_s'], expected_total)
        self.assertAlmostEqual(timed['speedup_total'], expected_total / timed['tetris_total_est_s'])
        still = case_timing(case([], [], targets=[[0, 0]]))
        self.assertEqual(still['tetris_travel_s'], 0.)
        self.assertEqual(still['sequential_serial_s'], 0.)
        self.assertIsNone(still['speedup_travel'])
        # 两边只付相同的起始开销，总时间加速比为 1。
        self.assertEqual(still['speedup_total'], 1.)


if __name__ == '__main__':
    unittest.main()
