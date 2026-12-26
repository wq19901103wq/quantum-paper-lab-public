import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fujii_lag as f


class FigureOrderTest(unittest.TestCase):
    def test_subpaths(self):
        raw = np.array([[2, 2], [3, 3], [1, 1], [2, 2]])
        np.testing.assert_array_equal(f.stitch(raw, [2, 2]), [[1, 1], [2, 2], [3, 3]])
        with self.assertRaises(ValueError):
            f.stitch(raw[[0, 1, 3, 2]], [2, 2])

    def test_joint_gaps(self):
        steps = np.random.default_rng(4).uniform(size=f.TEST)
        points = np.column_stack((steps[:-15], steps[15:]))
        z, row = f.recover(np.delete(points, [50, 65], axis=0))
        self.assertEqual(row['missing_pairs'], (50, 65))
        self.assertEqual(row['missing_values'], [65])
        steps[65] = np.nan
        np.testing.assert_allclose(z, steps)

    def test_bound_with_missing_targets(self):
        pred = np.array([.1, .8, np.nan])
        truth = np.array([.5, 1., .2])
        result = f.score(pred, truth)
        self.assertAlmostEqual(result['observed'], .2/1.25)
        self.assertAlmostEqual(result['lower'], (.396**2+.196**2)/(.502**2+1+1998))
        with self.assertRaises(ValueError):
            f.score(pred, truth+.1)

    def test_all_cases(self):
        result = f.evaluate(f.CACHE)
        self.assertFalse(result['paper_reproduced'])
        self.assertEqual(result['panels']['16_target']['matches'], [('16_1', 9999)])
        self.assertEqual(result['shifted_16_count'], 1999)
        self.assertEqual(result['panels']['17_target']['length'], 1999)
        cases = result['cases']
        self.assertEqual([r['key'] for r in cases if r['visible_excludes']], ['17_2', '17_4'])
        self.assertEqual([r['phase_excludes'] for r in cases], [None, None]+[True]*4)
        self.assertTrue(all(abs(r['delta']) > r['tolerance'] for r in cases))
