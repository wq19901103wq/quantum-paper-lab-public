"""Regression checks for the Fig. 6–10 variance multiplier bounds."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from detection_scale_bounds import compare, intersect


class ScaleTest(unittest.TestCase):
    def test_shared_endpoint(self):
        result = intersect([(5, 2., 3., 1.), (10, 4., 9., 1.)])
        self.assertTrue(result['feasible'])
        self.assertEqual(result['lower'], result['upper'])
        self.assertEqual((result['lower_ms'], result['upper_ms']), (10, 5))

    def test_different_active_exposures(self):
        with self.assertRaises(ValueError):
            intersect([(5, 0, 10., 2.)])
        result = intersect([(5, 1., 10., 2.), (10, 2., 10., 1.)])
        self.assertFalse(result['feasible'])
        self.assertEqual((result['lower'], result['upper']), (8., 5.5))

    def test_archived_detection_curves(self):
        rows = compare(ROOT/'results/detection-variance-20261215/reference.csv')
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(not r['feasible'] for r in rows))
        example = next(r for r in rows if (r['algorithm'], r['kind']) == ('gn_paper', 'empty'))
        self.assertEqual((example['lower_ms'], example['upper_ms']), (5, 80))
        self.assertAlmostEqual(example['lower'], .013095738)
        self.assertAlmostEqual(example['upper'], .011305195)
