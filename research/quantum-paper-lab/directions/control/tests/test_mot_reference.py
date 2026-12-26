import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mot_reference as m


class ReferenceTests(unittest.TestCase):
    def test_denominator(self):
        self.assertIsNone(m.normalized(1.,0.,1.,1.))
        self.assertIsNone(m.normalized(1.,1.,1.,0.))
        self.assertIsNone(m.normalized(1.,1.,0.,1.))
        self.assertEqual(m.normalized(0.,1.,1.,1.), 0.)
        self.assertEqual(m.normalized(2.,4.,1.,4.), 2.)

    def test_command_clipping(self):
        for mode in m.MODES:
            for rate in m.RATES:
                a = m.rules(-11.96435, mode, rate, np.zeros(2))
                for x in a.values():
                    self.assertEqual(x[-1], 1.)
                    self.assertTrue(np.all((0<=x) & (x<=1)))
                self.assertAlmostEqual(a['constant'][0]*50, 11.96435)
                self.assertAlmostEqual(a['shifted'][0]*50, max(0,11.96435+30.315*np.sign(float(rate))))

    def test_aggregate_all_trials(self):
        d = json.loads((m.OUT/'metrics.json').read_text())
        with (m.OUT/'trials.csv').open() as f:
            trials = list(csv.DictReader(f))
        self.assertEqual(len(trials), 5120)
        self.assertEqual(len(d['groups']), 10)
        self.assertLessEqual(d['max_replay_error'],1e-9)
        for group in d['groups']:
            mode, rate = group['mode'], group['rate']
            rows = [r for r in trials if r['mode']==mode and float(r['rate'])==rate]
            self.assertEqual([int(r['trial']) for r in rows], list(range(512)))
            for k, v in group['means'].items():
                a = np.array([float(r[k]) for r in rows])
                self.assertAlmostEqual(a.mean(), v)
                self.assertEqual(group['zeros'][k], int(sum(a==0)))
            z = next(x['means'] for x in d['groups'] if x['mode']==mode and x['rate']==0)
            for k, ratio in group['ratios'].items():
                g = group['means']
                if k == 'constant' and mode=='replace' and rate<0:
                    self.assertEqual(group['zeros'][k],512)
                    self.assertIsNone(ratio)
                    self.assertIsNone(group['delta'][k])
                    continue
                multiplier = 1. if k=='raw' else z[k]/g[k]
                self.assertAlmostEqual(ratio, g['policy']/z['policy']*multiplier)
                self.assertAlmostEqual(group['delta'][k], ratio-group['paper'])
