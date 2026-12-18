import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import atommovr_paper as paper


class PaperTest(unittest.TestCase):
    def test_crossings(self):
        self.assertEqual(paper.roots([3, 2, 1], [0, 2, 0]), [2.5, 1.5])
        self.assertEqual(paper.roots([1, 2, 3], [1, 1, 0]), [1, 2])
        self.assertEqual(paper.roots([1, 2], [2, 3]), [])

    def test_reflected_corner(self):
        grid = [[0.0]*10 for _ in range(10)]
        grid[0][0] = 1
        blurred = paper.smooth(grid)
        self.assertAlmostEqual(sum(map(sum, blurred)), 1)
        self.assertAlmostEqual(blurred[0][0], 0.4107719283, places=8)

    def test_original_budget(self):
        result = paper.analyze()
        rows = result['contours']
        self.assertEqual(len(rows), 41)
        s = result['figure4_stats']
        self.assertEqual((s['raw_author_ties'], s['raw_local_ties'], s['raw_reversals']), (4, 0, 25))
        self.assertEqual(s['unique_smooth_pairs'], 20)
        self.assertTrue(s['bc_to_hungarian'])
        self.assertAlmostEqual(s['mean_abs_s'], 2.539521, places=5)
        self.assertAlmostEqual(s['max_abs_s'], 6.537727, places=5)
        self.assertAlmostEqual(rows[39]['delta'], -s['max_abs_s'])
        self.assertEqual([len(rows[-1][k]) for k in ('author', 'local')], [3, 3])
        self.assertIsNone(rows[-1]['delta'])
        self.assertAlmostEqual(sum(abs(r['delta']) for r in rows[1:40:2])/20, 2.539521, 5)
        for src, n, m, mismatches in [('author', 316, 135, 8), ('local', 328, 124, 9)]:
            pair = result[src]['common']['NaiveParHung']
            self.assertEqual((pair['c'], pair['d']), (n, m))
            self.assertEqual(len(result[src]['caption_disagreements']), mismatches)
            self.assertEqual(result[src]['eligible_outside_slice'], 6)
            self.assertEqual(result[src]['undefined_inside_slice'], 2)
            self.assertEqual(result[src]['defined_below_cut_inside_slice'], int(src == 'local'))
        self.assertFalse(result['paper_reproduced'])
