"""Check the frozen-policy controls, shared random draws and reported intervals."""
import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.stats import t

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import mot_adaptation as m


class PolicyTests(unittest.TestCase):
    def test_same_sign_and_fixed_controls(self):
        u = np.array([-5., 0., 10.])
        for mode in m.MODES:
            for a, b in [('-0.82', '-1.6'), ('0.82', '1.6')]:
                for x, y in zip(m.condition(mode, a, u), m.condition(mode, b, u)):
                    np.testing.assert_equal(x, y)
        offsets, rule = m.condition('add', '0.82', u)
        np.testing.assert_allclose(offsets, u+30.315)
        np.testing.assert_allclose(rule[:24]*50, 44.815)
        self.assertEqual(rule[-1], 1.)
        offsets, rule = m.condition('replace', '-1.6', u)
        np.testing.assert_allclose(offsets, -30.315)
        np.testing.assert_equal(rule, np.r_[np.zeros(24), 1.])

    def test_corrected_paired_interval(self):
        x = np.array([-1., 2., 2., 3.])
        ci = m.interval(x)
        lo, hi = t.interval(1-.05/24, 3, loc=x.mean(), scale=x.std(ddof=1)/2)
        np.testing.assert_allclose([lo, hi], [ci['low'], ci['high']])

    def test_archive_shapes(self):
        hashes = json.loads((m.ARCHIVE/'checkpoints.json').read_text())
        self.assertEqual(len(hashes), 11)
        with np.load(m.ARCHIVE/'actions.npz', allow_pickle=False) as arrays:
            self.assertEqual(len(arrays), 16)
            for values in arrays.values():
                self.assertEqual(values.shape, (512, 28))
                self.assertTrue(np.isfinite(values).all())
                self.assertTrue((abs(values[:, :25]) <= 1).all())

    def test_all_pairs(self):
        data = json.loads((m.ARCHIVE/'metrics.json').read_text())
        self.assertEqual(data['replayed'], 8192)
        self.assertLessEqual(data['max_replay_error'], 1e-9)
        offsets, _ = m.inputs()
        with (m.ARCHIVE/'paired.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 5120)
        self.assertEqual(len(data['groups']), 10)
        for group in data['groups']:
            mode, rate = group['mode'], group['rate']
            selected = [r for r in rows if r['mode'] == mode and float(r['rate']) == rate]
            self.assertEqual([int(r['trial']) for r in selected], list(range(512)))

            def values(k):
                return np.array([float(r[k]) for r in selected])

            np.testing.assert_allclose(values('offset_MHz'), m.condition(mode, rate, offsets)[0])
            for k in ['initial', 'zero', 'fixed', 'final', 'upper']:
                self.assertAlmostEqual(values(k).mean(), group[k])
            self.assertTrue((values('upper') >= values('final')-1e-9).all())
            if not rate:
                np.testing.assert_equal(values('zero'), values('final'))
                self.assertFalse(group['contrasts'])
                continue
            for k in ['initial', 'zero', 'fixed']:
                self.assertEqual(group['contrasts'][k], m.interval(values('final')-values(k)))

    def test_last_step_explains_negative_replace_gap(self):
        with np.load(m.ARCHIVE/'actions.npz', allow_pickle=False) as arrays:
            slow, fast = arrays['replace_-0.82'], arrays['replace_-1.6']
        for group in (slow, fast):
            np.testing.assert_equal(group[:, :24].clip(0, 1), 0.)
        np.testing.assert_equal(slow[:, 24].clip(0, 1), 0.)
        self.assertTrue(np.all((fast[:, 24] > .9895) & (fast[:, 24] < .9951)))
        np.testing.assert_allclose(slow[:, 26], .1950395)
        np.testing.assert_allclose(fast[:, 26], .1)
        with (m.ARCHIVE/'paired.csv').open() as f:
            fixed = [float(r['fixed']) for r in csv.DictReader(f)
                     if r['mode']=='replace' and r['rate']=='-1.6']
        np.testing.assert_array_equal(fixed, fast[:, 27])
