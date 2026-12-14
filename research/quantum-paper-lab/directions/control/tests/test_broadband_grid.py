import io
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import broadband_grid as b


class BroadbandGridTests(unittest.TestCase):
    def test_continuous_equations(self):
        for fig in (5, 6):
            for e in b.PUMPS:
                r = b.root(fig, e)
                self.assertAlmostEqual(b.fidelity(fig, e, r), .51, places=14)
                self.assertAlmostEqual(r, b.numerical_root(fig, e), places=11)
                self.assertGreater(b.fidelity(fig, e, r-.001), .51)
                self.assertLess(b.fidelity(fig, e, r+.001), .51)

    def test_no_extrapolation(self):
        self.assertEqual(b.plot_width([(-6, .6), (0, .8), (6, .6)]), (None, None))
        self.assertEqual(b.plot_width([(-2, .5), (-1, .52), (1, .52), (2, .5)]), (3., 2))
        data = b.evaluate()
        self.assertEqual(sum(r['linear'] is not None for r in data['rows']), 7)
        self.assertEqual(sum(r['continuous_pass'] for r in data['rows']), 1)
        self.assertEqual(sum(abs(r['last_vertex_delta']) <= .05 for r in data['rows']
                             if r['last_vertex'] is not None), 1)

    def test_step_interval_and_endpoints(self):
        rows = b.evaluate()['rows']
        intervals = b.feasible_steps(rows)['intervals']
        self.assertEqual(len(intervals), 1)
        v = intervals[0]
        self.assertFalse(v['lower_closed'])
        self.assertTrue(v['upper_closed'])
        self.assertAlmostEqual(v['lower'], b.root(5, 1.)/99, places=14)
        self.assertAlmostEqual(v['upper'], (19.6+.05)/196, places=14)
        for h in (.1, (v['lower']+v['upper'])/2):
            for r in rows:
                n = math.floor(r['continuous']/(2*h))
                self.assertLessEqual(abs(2*n*h-r['paper']), .05+1e-13)
        for h in (v['lower']-1e-8, v['upper']+1e-8, .09, .11):
            self.assertTrue(any(abs(2*math.floor(r['continuous']/(2*h))*h-r['paper'])
                                > .05 for r in rows))
        self.assertIsNone(b.intersect((1, 2, False, True), (0, 1, True, True)))
        self.assertEqual(b.intersect((1, 2, True, True), (0, 1, True, True)),
                         (1, 1, True, True))

    def test_rounding_and_serialization(self):
        data = b.evaluate()
        self.assertTrue(all(not x['overlaps_target'] for x in data['frequency']['assumptions'].values()))
        self.assertAlmostEqual(data['frequency']['calculated'], .5012658227848102)
        self.assertEqual(json.loads(json.dumps(data, allow_nan=False))['threshold'], .51)
        stream = io.StringIO(newline='')
        writer = b.csv.DictWriter(stream, fieldnames=list(data['rows'][0]))
        writer.writeheader()
        writer.writerows(data['rows'])
        self.assertEqual(len(list(b.csv.DictReader(io.StringIO(stream.getvalue())))), 10)


if __name__ == '__main__':
    unittest.main()
