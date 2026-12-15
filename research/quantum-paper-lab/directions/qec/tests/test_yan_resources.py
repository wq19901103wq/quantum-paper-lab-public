import importlib.util
import itertools
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('yan_resources',
    Path(__file__).resolve().parents[1] / 'scripts/yan_resources.py')
yr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yr)


class ResourceTest(unittest.TestCase):
    def setUp(self):
        self.traces = json.loads((yr.RESULTS / 'layers.json').read_text())['rows']

    def test_author_trace(self):
        for trace in self.traces:
            main, alt = yr.compare(trace)
            layers = trace['layers']
            self.assertEqual(main['macs'], sum(l['retained'] * l['uses'] for l in layers))
            self.assertEqual(trace['grid']['T'], trace['d']+1)
            self.assertEqual(alt['within_rounding'], trace['d'] in (3, 5, 7))
            for key, width in yr.PE.items():
                cycles = sum(yr.ceildiv(l['retained']*l['uses'], width) for l in layers)
                self.assertLessEqual(main[key+'_low'], 11*cycles/10)
                self.assertGreaterEqual(main[key+'_high'], 11*cycles/10)

    def test_reject_changed_reuse_or_mask(self):
        trace = self.traces[0]
        for key in ('uses', 'weights', 'retained'):
            trace['layers'][1][key] += 1
            with self.assertRaises(ValueError):
                yr.compare(trace)
            trace['layers'][1][key] -= 1
        trace['layers'][-1]['protected'] = False
        with self.assertRaises(ValueError):
            yr.compare(trace)

    def test_clock_bounds_exhaustively(self):
        for vals in itertools.product(range(10), repeat=3):
            low, high = yr.cycles(sum(vals), 3, 2, 4)
            exact = (sum((v+3)//4 for v in vals) + 1)*11/10
            self.assertLessEqual(low, exact)
            self.assertGreaterEqual(high, exact)

    def test_effective_grid(self):
        main, variant = yr.compare(self.traces[-1])
        self.assertEqual((main['min_positions'], main['max_positions']), (720, 720))
        self.assertEqual((main['positions'], variant['positions']), (1000, 900))
        self.assertTrue(variant['VP1902_excluded'])
        self.assertGreater(variant['VP1902_low'], 314.5)
