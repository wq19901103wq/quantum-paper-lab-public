"""Behavior checks for the local column scheduler (stdlib only)."""
import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from ppm_columns import ColumnsScheduler, evaluate_pair, summarize
from ppm_rectangular import source_shape, make_board, RectScheduler


def case(L, sources):
    M, c0 = source_shape(L)
    return dict(dataset='test', L=L, trial=0, source_sites=sources,
                target_sites=[[r,c] for r in range(L) for c in range(c0,c0+L)])


class ColumnsTests(unittest.TestCase):
    def test_two_deficits_same_batch(self):
        # Two adjacent donors can move together without crossing.
        c = case(4, [[r,c] for r, cols in enumerate(
            ([0,1,2,3,4], [0,1,2,3,4], [1,2,3], [1,2,3])) for c in cols])
        s = ColumnsScheduler(4, c['source_sites'], c['target_sites'])
        score, moves = s.column_plan(0, s.row_counts())
        self.assertEqual(score[0], 2)
        self.assertEqual([t[0] for _,_,t in moves], [2,3])
        s.run_batch('col', 0, moves)
        self.assertEqual(s.row_counts(), [4]*4)
        self.assertEqual(s.build(), 'assembled')

    def test_stationary_blocker(self):
        c = case(4, [[r,c] for r, cols in enumerate(
            ([0,1,2,3,4], [0,1,2,3], [1,2,3], [1,2,3,4])) for c in cols])
        s = ColumnsScheduler(4, c['source_sites'], c['target_sites'])
        self.assertEqual(s.column_plan(0, s.row_counts())[0][0], 0)

    def test_column_dp_against_exhaustive(self):
        rng = random.Random(400)
        for _ in range(100):
            L = 4
            M, _ = source_shape(L)
            c = case(L, [[r,col] for r in range(L) for col in range(M)
                         if rng.random()<.5])
            s = ColumnsScheduler(L, c['source_sites'], c['target_sites'])
            counts = s.row_counts()
            for col in range(M):
                rows = sorted(r for r,cc in s.occ if cc==col)
                vacancies = [r for r in range(L) if counts[r]<L and (r,col) not in s.occ]
                options = [[r]+(vacancies if counts[r]>L else []) for r in rows]
                candidates = []
                for ends in itertools.product(*options):
                    if all(a<b for a,b in zip(ends,ends[1:])):
                        candidates.append((-sum(r!=d for r,d in zip(rows,ends)),
                                           sum(abs(r-d) for r,d in zip(rows,ends)), ends))
                best = min(candidates)
                score, moves = s.column_plan(col, counts)
                self.assertEqual(score[:2], (-best[0], best[1]))
                if moves:
                    s.verify_batch('col', col, moves)

    def test_fallback_keeps_partial_schedule(self):
        class NoColumn(ColumnsScheduler):
            def column_plan(self, col, counts):
                return (0, 0, col), []
        c = case(4, [[r,c] for r,cols in enumerate(
            ([0,1,2,3,4], [1,2,3], [1,2,3,4], [1,2,3,4])) for c in cols])
        s = NoColumn(4, c['source_sites'], c['target_sites'])
        self.assertEqual(s.build(), 'assembled')
        self.assertTrue(s.fallback_used)
        self.assertTrue(s.steps)

    def test_failures_retained_and_no_false_zero_mean(self):
        r = evaluate_pair(case(4, [[0,0]]))
        self.assertEqual(r['columns']['status'], 'insufficient_atoms')
        row = summarize([r])[0]
        self.assertEqual(row['inputs'], 1)
        self.assertEqual(row['paired'], 0)
        self.assertEqual(row['columns_success_rate'], 0)
        self.assertIsNone(row['columns_steps_mean'])
        self.assertIsNone(row['paired_steps_delta_mean'])

    def test_crossing_and_stationary_collision_rejected(self):
        c = case(4, [[0,0],[1,0],[3,0]])
        s = ColumnsScheduler(4, c['source_sites'], c['target_sites'])
        with self.assertRaises(AssertionError):
            s.run_batch('col', 0, [((0,0),(0,0),(2,0))])
        with self.assertRaises(AssertionError):
            s.run_batch('col', 0, [((0,0),(0,0),(3,0)), ((3,0),(3,0),(0,0))])

    def test_random_assembly_conservation_and_replay(self):
        for L in (4,8,16):
            for seed in range(12):
                sources, targets = make_board(L, seed)
                c = case(L, sources)
                s = ColumnsScheduler(L, sources, targets)
                status = s.build()
                self.assertEqual(status, 'assembled' if len(sources)>=L*L else 'insufficient_atoms')
                replay = RectScheduler(L, sources, targets)
                for batch in s.steps:
                    moves = [(tuple(map(int,m['atom'].split(','))),
                              tuple(m['start']),tuple(m['target'])) for m in batch['moves']]
                    replay.run_batch(batch['kind'],batch['line'],moves)
                self.assertEqual(replay.occ, s.occ)
                self.assertEqual(set(s.occ.values()), set(map(tuple,sources)))


if __name__ == '__main__':
    unittest.main()
