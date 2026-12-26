"""Check interval coverage, the expected physical bound and zero-drift reference."""
import csv
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import mot_expectation as m
from mot_limits import reward_ceiling


class TerminalBoundTests(unittest.TestCase):
    def test_all_terminal_rates_and_both_signs(self):
        for rate, mhz in [(.33, 2), (.82, 5), (1.6, 10)]:
            for sign in (-1, 1):
                a, b = m.drift_interval(sign*rate)
                for episode in range(139984, 140001):
                    time = (episode-30000)/10000
                    for v in (min(5., rate*time)*6.063, min(30., mhz*time)):
                        self.assertGreaterEqual(sign*v, a-1e-12)
                        self.assertLessEqual(sign*v, b+1e-12)
        self.assertLess(2/6.063, .33)
        with self.assertRaises(ValueError):
            m.drift_interval(0.)

    def test_multiplier_and_continuous_extrema(self):
        mean = quad(lambda x: abs(x)*norm.pdf(x, 1, .2), -3, 4, points=[0.])[0]
        self.assertAlmostEqual(m.absolute_normal(), mean, 11)
        det = -np.arange(9., 13.)
        env = SimpleNamespace(det_L=det, L_exp=1-.1*(det+10.5)**2,
                              det_T=np.array([-15., -22., -30.]),
                              temperature=lambda x: 2+abs(x+22))
        bound = m.envelope(env)
        self.assertAlmostEqual(bound(-1., 1.), mean/2)
        self.assertEqual(bound(-30., -20.), 0.)
        for offset in [-11.5, 0., 5., 39.]:
            self.assertAlmostEqual(bound(offset, offset), reward_ceiling(env, offset, [mean])[2])

    def test_reference_clipping_and_penalty(self):
        r = m.lower(np.tile([0., 8., 10., 99.], 1024))
        self.assertEqual(r['clipped'], 1024)
        self.assertAlmostEqual(r['capped_mean'], 7.)
        self.assertAlmostEqual(r['lower'], 7.-10*np.sqrt(np.log(40)/8192))
        self.assertEqual(m.lower(np.zeros(100))['lower'], 0.)

    def test_independent_readback(self):
        metrics = json.loads((m.OUT/'metrics.json').read_text())
        for mode in m.MODES:
            with np.load(m.OUT/(mode+'.npz'), allow_pickle=False) as saved:
                values = saved['values']
            self.assertEqual(values.shape, (8, 512, 28))
            r = metrics['controls'][mode]
            self.assertEqual(m.lower(values[:,:,27].ravel())['lower'], r['lower'])
            self.assertLessEqual(r['replay_error'], 1e-9)
        with (m.OUT/'bounds.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        for row in rows:
            self.assertLessEqual(float(row['upper']), float(row['coarse'])+1e-10)
            self.assertAlmostEqual(float(row['upper'])/float(row['zero_lower']), float(row['ratio_upper']))
            self.assertAlmostEqual(float(row['difference']), float(row['ratio_upper'])-float(row['paper']))
