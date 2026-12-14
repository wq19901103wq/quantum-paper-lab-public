"""ppm_rectangular 单测：确定性、几何、回放验证、指标口径和"不变量"回归。

用 unittest；不依赖 numpy/scipy，只使用 Python 3 标准库。
"""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ppm_rectangular as P


def archived_inputs():
    return P.load_archived_cases(P.ROOT / 'results/ppm-20261028/cases.jsonl.gz')


class GeometryTests(unittest.TestCase):
    def test_source_shape(self):
        # M = ceil(2.5L)，c0 = (M-L)//2
        for L, M, c0 in ((4, 10, 3), (8, 20, 6), (16, 40, 12), (24, 60, 18),
                         (30, 75, 22), (32, 80, 24)):
            self.assertEqual(P.source_shape(L), (M, c0))

    def test_board_deterministic(self):
        s1 = P.make_board(8, P.derive_seed([20261028, 1, 8, 0]))
        s2 = P.make_board(8, P.derive_seed([20261028, 1, 8, 0]))
        s3 = P.make_board(8, P.derive_seed([20261028, 1, 8, 1]))
        self.assertEqual(s1, s2)
        self.assertNotEqual(s1, s3)

    def test_archive_roundtrip(self):
        cases = archived_inputs()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'cases.jsonl.gz'
            with gzip.open(path, 'wt', encoding='utf-8') as fh:
                for case in cases[:5]:
                    fh.write(json.dumps(
                        dict(case=dict(dataset='paper-rect', L=case['L'],
                                       trial=case['trial'],
                                       source_sites=case['source_sites'],
                                       target_sites=case['target_sites'],
                                       geometry='compact', side=case['L'])))+'\n')
            loaded = P.load_archived_cases(path)
            self.assertEqual(len(loaded), 5)
            self.assertEqual(loaded[0]['source_sites'], cases[0]['source_sites'])
            self.assertEqual(loaded[0]['target_sites'], cases[0]['target_sites'])


class SchedulingTests(unittest.TestCase):
    def test_single_batch_verify_rejects_crossing(self):
        # 排成 A:1→5, B:2→3：起点有序但终点逆序（越过），必须被逐批验证拒绝；
        # 同时给出一个不推荐的对照（起点/终点都保序）应能通过，防止误拒。
        L, M, c = 6, 15, 4
        r = 0
        occ = {(r, 0): (r, 0), (r, 1): (r, 1), (r, 2): (r, 2)}
        sched = P.RectScheduler(L, [list(cell) for cell in occ],
                                [[r, c + i] for r in range(L)
                                 for i in range(L)])
        sched.occ = occ
        bad = [((0, 1), (0, 1), (0, 5)), ((0, 2), (0, 2), (0, 3))]
        with self.assertRaises(AssertionError):
            sched.verify_batch('row', 0, bad)
        good = [((0, 0), (0, 0), (0, 5)), ((0, 1), (0, 1), (0, 6)),
                ((0, 2), (0, 2), (0, 7))]
        self.assertEqual(sched.verify_batch('row', 0, good), 5)

    def test_verify_rejects_stationary_block(self):
        # 移动区间穿过静止原子
        occ = {(0, 0): (0, 0), (0, 3): (0, 3)}
        sched = P.RectScheduler(4, [list(cell) for cell in occ],
                                [[r, 3 + i] for r in range(4) for i in range(4)])
        sched.occ = occ
        bad = [((0, 0), (0, 0), (0, 5))]
        with self.assertRaises(AssertionError):
            sched.verify_batch('row', 0, bad)

    def test_hand_assembles_and_metrics(self):
        # 每行分子在两侧 margin，需要一次保序压实到目标块 3..6。
        # 期望：4 行各 1 批；每批 max_displacement=2。
        L = 4
        rows = [[0, 1, 2, 7, 8, 9] for _ in range(L)]
        sources = [[r, c] for r in range(L) for c in rows[r]]
        targets = [[r, c] for r in range(L) for c in range(3, 7)]
        sched = P.RectScheduler(L, sources, targets)
        self.assertEqual(sched.build(), 'assembled')
        m = sched.metrics()
        self.assertEqual(m['steps'], 4)
        self.assertEqual(m['parallel_displacement'], 8)      # 4 × 2
        self.assertEqual(m['total_displacement'], 32)        # 4 × 8
        self.assertEqual(m['longest_path'], 2)
        # 末态：目标块恰好填满，原子数守恒
        self.assertTrue(sched.target_set <= set(sched.occ))
        self.assertEqual(len(sched.occ), len(sources))
        # 并行位移就是各批最大位移之和（此处明确不等于批数）
        self.assertEqual(m['steps'], 4)
        self.assertNotEqual(m['parallel_displacement'], m['steps'])

    def test_no_deadlock_on_sufficient_archived(self):
        from collections import Counter
        counts = Counter(P.evaluate_case(c)['status'] for c in archived_inputs())
        self.assertEqual(counts, {'assembled': 493, 'insufficient_atoms': 7})


class MetricDefinitionTests(unittest.TestCase):
    def test_parallel_vs_total(self):
        # 每行 4 原子（左右缘各 2）：一行一次性保序压实到 3..6，
        # steps 按批次计、parallel 按批最大位移计，都小于全原子路程总和；
        # 不能拿“原子路程之和”冒充“并行位移”。
        L, M, c0 = 4, 10, 3
        rows = {0: [0, 1, 8, 9], 1: [0, 1, 8, 9], 2: [0, 1, 8, 9],
                3: [0, 1, 8, 9]}
        sources = [[r, c] for r in range(L) for c in rows[r]]
        targets = [[r, c] for r in range(L) for c in range(c0, c0 + L)]
        sched = P.RectScheduler(L, sources, targets)
        self.assertEqual(sched.build(), 'assembled')
        m = sched.metrics()
        self.assertEqual(m['steps'], 4)          # 每行一批
        self.assertEqual(m['parallel_displacement'], 12)  # 4 批 × 最大位移 3
        self.assertEqual(m['total_displacement'], 48)     # 4 行 × 12
        self.assertEqual(m['longest_path'], 3)
        self.assertEqual(m['rect_matching_cost'], 0.48)
        self.assertGreater(m['total_displacement'],
                           m['parallel_displacement'])

    def test_replay_steps_struct(self):
        # 生成一组批结构：kind/line/moves/max_displacement 字段齐全
        cases = archived_inputs()
        sched = P.RectScheduler(cases[0]['L'], cases[0]['source_sites'],
                                cases[0]['target_sites'])
        self.assertEqual(sched.build(), 'assembled')
        for step in sched.steps:
            self.assertIn(step['kind'], ('row', 'col'))
            self.assertIsInstance(step['line'], int)
            self.assertGreaterEqual(step['max_displacement'],
                                    max(abs(m['target'][0] - m['start'][0])
                                        + abs(m['target'][1] - m['start'][1])
                                        for m in step['moves']))
            self.assertTrue(step['moves'])


class SeedConsistencyTests(unittest.TestCase):
    def test_archived_inputs(self):
        cases = archived_inputs()
        P.check_archive(cases)
        with self.assertRaises(ValueError):
            P.check_archive(cases[:-1] + [cases[0]])
        with self.assertRaises(ValueError):
            P.check_archive(cases[1:])

    def test_budget_l30_l32_count(self):
        cases = P.budget_cases(50)
        by = {}
        for c in cases:
            by[c['L']] = by.get(c['L'], 0) + 1
        self.assertEqual(by, {30: 50, 32: 50})


if __name__ == '__main__':
    unittest.main()
