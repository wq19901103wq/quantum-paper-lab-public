import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import detection_replay as d
import replay_wiener


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = json.loads((d.HERE/'scores.json').read_text())
        cls.metrics,cls.v,cls.r = d.evaluate(cls.inputs)

    def test_budgets(self):
        manifest = json.loads((d.HERE/'frames.json').read_text())
        self.assertEqual([len(r) for r in manifest.values()],[120]*12)
        self.assertEqual(len({h for rows in manifest.values() for _,h in rows}),1440)
        for i,ms in enumerate(d.EXPOSURES_MS):
            self.assertEqual([seed for seed,_ in manifest[str(ms)]],
                             [20261102+100000*i+k for k in range(120)])
        self.assertEqual(len(self.inputs),60)
        for r in self.inputs:
            self.assertEqual(r['empty_sites']+r['occupied_sites'],160000)

    def test_calibration_independent(self):
        rng = np.random.default_rng(42)
        truth = rng.random((120,1600)) > .45
        x = rng.normal(size=truth.shape)+truth*3.
        a = d.stats(x,truth)
        x[20:] += 50
        b = d.stats(x,truth)
        for k in ('empirical','gaussian'):
            self.assertEqual(a[k]['threshold'],b[k]['threshold'])
            self.assertLess(a[k]['fp'],b[k]['fp'])
            self.assertEqual(b[k]['fp'],b['empty_sites'])

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            d.stats(np.zeros((119,1600)),np.zeros((119,1600),bool))
        with self.assertRaises(ValueError):
            d.evaluate(self.inputs[:-1])

    def test_reference_and_counts(self):
        self.assertEqual(len(self.v),192)
        self.assertEqual(len(self.r),104)
        self.assertEqual(sum(r['visibility']!='visible' for r in self.v),9)
        self.assertEqual(sum(r['joint'] for r in self.r if r['method'] in d.NEW),0)
        for r in self.r:
            self.assertEqual(r['fp_n']+r['fn_n'],160000)
            self.assertAlmostEqual(r['fn_count']/r['fn_n'],r['fn_local'])

    def test_old_table(self):
        with (d.BASE/'detection-variance-20261215/comparison.csv').open() as f:
            ref = {(r['variant'],int(float(r['exposure_ms'])),r['kind']):r
                   for r in csv.DictReader(f)}
        for r in self.v:
            if r['method'] in d.OLD:
                old = ref[r['method'],r['exposure_ms'],r['kind']]
                self.assertAlmostEqual(r['local'],float(old['main_var']),places=9)
                self.assertEqual(r['within'],int(old['within_half_width']))

    def test_balance_including_existing_run(self):
        rows = json.loads((d.HERE/'balance_scores.json').read_text())
        stored = json.loads((d.BASE/'author-detection-full-20261102/metrics.json').read_text())
        known = {r['exposure_ms']:r for r in stored['records'] if r['algorithm']=='wiener10'}
        for r in rows:
            self.assertEqual(sum(r['frame_errors']),r['empirical']['fp']+r['empirical']['fn'])
            if r['balance']==10:
                for k in ('fp','fn'):
                    self.assertEqual(r['empirical'][k],known[r['ms']][k])
        result = replay_wiener.compare(rows)
        self.assertEqual(result['empirical']['errors_minimizers'],[15])
        self.assertEqual(result['paired_empirical']['errors_15_minus_10'],-38)
        self.assertGreater(result['paired_empirical']['descriptive_normal_interval'][1],0)
        with self.assertRaises(ValueError):
            replay_wiener.compare(rows[:-1])

    def test_slope(self):
        values = [r for r in self.inputs if r['algorithm']=='gn81']
        s = [r['exposure_ms']/1000 for r in values]
        y = [.11*(r['occupied_mean']-r['empty_mean']) for r in values]
        xc = [v-sum(s)/len(s) for v in s]
        slope = sum(a*b for a,b in zip(xc,y))/sum(a*a for a in xc)
        self.assertAlmostEqual(slope,self.metrics['methods']['gn81']['slope_pe_s'])
        self.assertEqual(self.metrics['methods']['gn81']['visible_hits'],7)
