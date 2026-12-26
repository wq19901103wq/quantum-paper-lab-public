import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ralph_variance as rv


class VarianceBounds(unittest.TestCase):
    def test_signal_and_tangencies(self):
        self.assertIsNone(rv.capacity(.01, 5))
        self.assertEqual(rv.capacity(1, .5, 2), 0.)
        for n,b in [(1,0), (3,4)]:
            self.assertIsNone(rv.numeric(n,'s',b))
            self.assertIsNone(rv.bound(n,'s',b))
            self.assertIsNotNone(rv.numeric(n+.01,'s',b))

    def test_loss_requires_reoptimizing(self):
        self.assertIsNone(rv.old.v_max_for_capacity(5,rv.old.c_fock(5),eta=.9))
        upper = rv.numeric(5,'F',eta=.9)
        self.assertAlmostEqual(upper, .18167658642, places=10)
        self.assertAlmostEqual(upper, rv.bound(5,'F',eta=.9), places=12)
        for v, sign in [(.18,1),(.19,-1)]:
            self.assertGreater(sign*(rv.capacity(v,5,eta=.9)-rv.old.c_fock(5)),0)

    def test_ideal_peak_can_be_the_wrong_root(self):
        n = 2.2
        legacy = rv.old.v_max_for_capacity(n, rv.BENCH['s'](n), eta=.9)
        self.assertAlmostEqual(legacy, 5/27, places=12)
        self.assertGreater(rv.capacity(.24, n, eta=.9), rv.BENCH['s'](n))
        self.assertAlmostEqual(rv.numeric(n, 's', eta=.9), 9/31, places=12)

    def test_examples_are_not_equalities(self):
        for key, v in [('s',.48), ('F',.33)]:
            target = rv.BENCH[key](5)
            self.assertGreater(rv.capacity(v,5),target)
            self.assertLess(rv.capacity(v+.01,5),target)
            self.assertGreater(rv.bound(5,key)-v,.005)

    def test_asymptotes_and_detector_reference(self):
        for k,v in [('s',.5), ('F',1/math.e)]:
            self.assertAlmostEqual(rv.limit(k,1),v,places=13)
            self.assertIsNone(rv.limit(k,1/(1+v)-.0001))
            self.assertGreater(rv.limit(k,1/(1+v)+.0001),0)
        a = rv.asymptotic()
        self.assertGreater(a['F']['squeezing'][1]['old_delta'],.5)
        self.assertLess(a['F']['squeezing'][1]['delta'],.5)
        self.assertGreater(a['example']['inferred_gap'],0)
        self.assertLess(a['example']['direct_gap'],0)

    def test_all_figures_and_gaps(self):
        with tempfile.TemporaryDirectory() as out:
            a = rv.run(Path(out)/'metrics.json')
            self.assertTrue(a['paper_reproduced'])
            self.assertFalse(a['original_thresholds'])
            self.assertEqual(sum(a['figure_counts'].values()),8523)
            self.assertEqual(sum(t['feasible'] for t in a['thresholds'].values()),11441)
            self.assertEqual(sum(len(t['legacy_missed']) for t in a['thresholds'].values()),27)
            self.assertEqual([w['n'] for t in a['thresholds'].values()
                              for w in t['legacy_wrong_bound']], [2.2])
            self.assertEqual(len(a['channels']['rows']),38)
            self.assertAlmostEqual(a['channels']['p5_literal_snr'],120.75)
            self.assertAlmostEqual(a['channels']['eq8_snr'],30)
            archived = json.loads((rv.BASE/'metrics.json').read_text())
            self.assertEqual(a['checks'],archived['checks'])
