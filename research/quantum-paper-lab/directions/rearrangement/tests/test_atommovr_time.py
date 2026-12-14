"""Tests for missing samples, curve integration and archived Fig. 5e results."""
import copy
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('atommovr_time', BASE/'scripts/atommovr_time.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class TimeComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = [json.loads((BASE/p).read_text()) for p in mod.SOURCES]
        cls.metrics, cls.rows = mod.analyze(*cls.data)

    def test_crossing_and_missing_break(self):
        roots = mod.crossings([(0,-2),(1,2),(2,None),(3,-1)])
        self.assertEqual(roots,[dict(bracket=[0,1],probability=0.5)])
        self.assertEqual(mod.crossings([(0,-1),(1,0),(2,1)]),
                         [dict(bracket=[1,1],probability=1)])

    def test_integrals_do_not_bridge_or_cancel_absolute_area(self):
        s = mod.stats([(0,-2),(1,2),(2,None),(3,100)])
        self.assertEqual(s['integrated_width'],1)
        self.assertEqual(s['signed_area_ms_probability'],0)
        self.assertEqual(s['absolute_area_ms_probability'],1)
        self.assertIsNone(mod.stats([(0,None)])['point_mean_ms'])

    def test_invalid_count_mean_and_rate(self):
        for key,value in [('mean_success_time_ms',2),('successes',401),('success_rate',0.5)]:
            d = copy.deepcopy(self.data[0])
            d[key][0][0][0] = value
            with self.assertRaises(ValueError):
                mod.validate(d)

    def test_display_endpoints_and_zero(self):
        self.assertFalse(mod.visible(0,0,0.25))
        self.assertTrue(mod.visible(1,2,0.9))
        self.assertFalse(mod.visible(1,2,0.925))
        self.assertEqual(len(self.rows),35)
        zero = [r for r in self.rows if r['probability']==1]
        self.assertEqual(len(zero),2)
        self.assertTrue(all(r['author_gap_ms'] is None and r['fresh_gap_ms'] is None for r in zero))
        self.assertFalse(self.metrics['paper_reproduced'])

    def test_archived_crossings_and_optima(self):
        layouts = self.metrics['layouts']
        c = layouts['CHECKERBOARD']['curves']
        self.assertAlmostEqual(c['author']['crossings'][0]['probability'],0.9024883799539094)
        self.assertAlmostEqual(c['fresh']['crossings'][0]['probability'],0.9020804210125958)
        s = layouts['ZEBRA_HORIZONTAL']
        self.assertEqual(len(s['curves']['fresh']['crossings']),2)
        self.assertEqual(s['curves']['fresh']['crossings'][1]['bracket'],[0.7,0.8])
        self.assertFalse(s['algorithms']['NaiveParHung']['optimum_position_preserved'])
        self.assertEqual(layouts['SEPARATE']['curves']['fresh']['crossings'],[])

    def test_low_count_and_threshold_sensitivity(self):
        l = self.metrics['layouts']['SEPARATE']
        self.assertEqual(l['curves']['gap_shift']['stats']['points'],9)
        self.assertEqual(l['excluding_any_low_success']['gap_shift']['stats']['points'],8)
        self.assertAlmostEqual(l['excluding_any_low_success']['gap_shift']['stats']['point_mae_ms'],0.9338416021132883)
        self.assertIsNone(l['algorithms']['InsideOut']['success_thresholds']['0.95']['fresh'])
        s = self.metrics['layouts']['ZEBRA_HORIZONTAL']['algorithms']['NaiveParHung']['success_thresholds']
        self.assertIn(0.8,s['0.95']['common_probabilities'])
        self.assertNotIn(0.85,s['0.95']['common_probabilities'])
        self.assertEqual(s['0.99']['author']['probability'],0.7)
        self.assertEqual(s['1.0']['common_probabilities'],[0.5,0.6])
        for d in self.data:
            for a in range(2):
                eligible = [i for i,p in enumerate(d['probabilities'])
                            if mod.visible(a,2,p) and all(x['successes'][b][2][i]>10
                            for x in self.data for b in range(2))]
                self.assertEqual(mod.optimum(d,a,2,eligible)['probability'],0.4)

    def test_optimum_ties_and_empty(self):
        d = copy.deepcopy(self.data[0])
        d['mean_success_time_ms'][0][0][6:8] = [10,10]
        self.assertEqual(mod.optimum(d,0,0,[6,7])['tied_probabilities'],[0.4,0.5])
        self.assertIsNone(mod.optimum(d,0,0,[]))

    def test_cli_determinism_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            command = [sys.executable,'-B','scripts/atommovr_time.py','--output',str(out)]
            subprocess.run(command,cwd=BASE,check=True)
            before = (out.read_bytes(),out.with_name('comparison.csv').read_bytes())
            subprocess.run(command,cwd=BASE,check=True)
            self.assertEqual(before,(out.read_bytes(),out.with_name('comparison.csv').read_bytes()))
            self.assertFalse(json.loads(before[0])['paper_reproduced'])
            with out.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),35)
            self.assertTrue(all(r['gap_shift_ms']=='' for r in rows if r['probability']=='1.0'))


if __name__ == '__main__':
    unittest.main()
