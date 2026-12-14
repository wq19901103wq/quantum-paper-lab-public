"""Analytic edge cases and archived mixture regression."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from colmenarez_bridge import analyze, interval, intersect


class BridgeTest(unittest.TestCase):
    def test_closed_intervals(self):
        self.assertEqual(interval(0, 1, .5, .25), [[.25, .75]])
        self.assertEqual(interval(1, 0, .5, .25), [[.25, .75]])
        self.assertEqual(interval(.5, .5, .5, 0), [[0., 1.]])
        self.assertEqual(interval(.5, .5, 0, .1), [])
        self.assertEqual(interval(0, 1, 1, 0), [[1., 1.]])
        self.assertEqual(interval(0, 1, 2, .1), [])
        # A narrow feasible set would be missed by an ordinary sampling grid.
        self.assertTrue(interval(0, 1, .123456789, 1e-12))
        with self.assertRaises(ValueError):
            interval(0, 1, .5, -1)

    def test_empty_intersection(self):
        rows = [dict(key='a', readable=True, intervals=[[0, .2]]),
                dict(key='b', readable=True, intervals=[[.3, 1]])]
        result = intersect(rows)
        self.assertEqual(result['intervals'], [])
        self.assertEqual(result['lower_points'], ['b'])
        self.assertEqual(result['upper_points'], ['a'])

    def test_archives(self):
        result = analyze()
        self.assertEqual(len(result['points']), 75)
        self.assertEqual(sum(p['readable'] for p in result['points']), 67)
        self.assertEqual(result['endpoints']['original']['outside'], 63)
        self.assertEqual(result['endpoints']['extra_x']['outside'], 0)
        low, high = result['global_intersection']['intervals'][0]
        self.assertAlmostEqual(low, .9740347079623674)
        self.assertEqual(high, 1)
        self.assertEqual(result['global_intersection']['lower_points'], ['d3:i13'])
        for r in result['points']:
            if not r['readable']:
                self.assertIsNone(r['intervals'])
                continue
            for w in (low, (1+low)/2, high):
                value = (1-w)*r['original']+w*r['extra_x']
                self.assertLessEqual(abs(value-r['figure']), r['limit']+1e-16)
        limiting = next(r for r in result['points'] if r['key'] == 'd3:i13')
        w = low-1e-8
        self.assertGreater(abs((1-w)*limiting['original']+w*limiting['extra_x']-limiting['figure']), limiting['limit'])
        self.assertFalse(result['original_rule_model_dependent'])


if __name__ == '__main__':
    unittest.main()
