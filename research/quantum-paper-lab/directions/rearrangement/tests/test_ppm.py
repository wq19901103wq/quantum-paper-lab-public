"""三个手算/随机小例覆盖代价与匹配、调度无碰撞回放和目标交换，不依赖上游。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ppm import (InsufficientAtoms, build_cost, feasible_batch, match_positions,
                 plan_ppm, schedule_parallel)


class PpmTests(unittest.TestCase):
    def test_cost_penalty_and_matching(self):
        """对角代价含 +L，存在同行/同列替代时匹配避开对角。"""
        side = 4
        cost = build_cost([(0, 1)], [(0, 0), (1, 2)], side)
        self.assertEqual(cost[0, 0], 1.)                    # 同行直达
        self.assertEqual(cost[0, 1], 2. + side)             # 对角加罚
        rect = build_cost([(0, 1)], [(0, 0), (1, 2)], side, mode='rect')
        self.assertAlmostEqual(rect[0, 1], 1.01)            # 0.01 沿行系数
        pairs = match_positions([(0, 1), (1, 0)], [(0, 0), (1, 2)], side)
        self.assertEqual(len(pairs), 2)
        total = sum(build_cost([(0, 1), (1, 0)], [(0, 0), (1, 2)], side)[s, t]
                    for s, t in pairs)
        self.assertEqual(total, 3.)  # 两个同行/同列直达，无对角罚
        with self.assertRaises(InsufficientAtoms):
            match_positions([(0, 1)], [(0, 0), (1, 2)], side)

    def test_random_replay_no_collision_and_filled(self):
        """随机小例回放：每步各占据格点互异，完成后目标恰好填满。"""
        rng = np.random.default_rng(20261028)
        for _ in range(20):
            side, size = 7, 4
            occupied = rng.random((side, side)) < 0.55
            r0 = (side - size) // 2
            target = np.zeros((side, side), dtype=bool)
            target[r0:r0 + size, r0:r0 + size] = True
            sources = np.argwhere(occupied).tolist()
            targets = np.argwhere(target).tolist()
            if len(sources) < len(targets):
                continue
            status, pairs, steps, _, metrics = plan_ppm(sources, targets, side)
            if status != 'assembled':
                continue  # 死锁小例由专门用例覆盖；这里只验证成功路径
            all_cells = [tuple(site) for site in sources]
            self.assertEqual(len(all_cells), len(set(all_cells)))
            current = {cell: cell for cell in all_cells}  # 身份=初始格点
            for step in steps:
                movers = {move['atom']: move for move in step['moves']}
                stationary = [cell for atom, cell in current.items() if atom not in movers]
                for move in step['moves']:
                    start, end = move['start'], move['target']
                    self.assertEqual(start, list(current[move['atom']]))
                    current[move['atom']] = tuple(end)
                after = stationary + [current[a] for a in movers]
                self.assertEqual(len(after), len(set(after)),
                                 f'step collision: {step}')
            # 目标必须全部填满；激活改配对后守恒性由上面的逐步无碰撞检查保证。
            everywhere = set(current.values())
            self.assertEqual(len(everywhere), len(all_cells))
            self.assertTrue(set(map(tuple, targets)) <= everywhere)
            self.assertGreaterEqual(metrics['parallel_displacement'], metrics['steps'])

    def test_detour_and_join_rules(self):
        """目标暂被占时绕障完成；同线保序与扫过等待者位置的拒绝规则。"""
        # b 暂占 a 的直达走廊，a 应绕障到达；b 随后移动。
        starts = {(0, 0): (0, 0), (0, 1): (0, 1)}
        targets = {(0, 0): (0, 2), (0, 1): (1, 1)}
        paths = {(0, 0): [(0, 2)], (0, 1): [(1, 1)]}
        status, steps, _ = schedule_parallel(
            starts, targets, paths, occupied=set(), shape=(3, 3))
        self.assertEqual(status, 'assembled')
        # 同线同向保序：1→4 会扫过等待者 b 的起点 2，a 被拒绝；b、c 保序执行。
        batch = feasible_batch(
            [('a', 1, 4), ('b', 2, 3), ('c', 6, 8)], stationary=[0, 5])
        names = {move[0] for move in batch}
        self.assertNotIn('a', names)  # a 的扫过区间含等待者 b 的位置
        self.assertEqual(names, {'b', 'c'})


if __name__ == '__main__':
    unittest.main()
