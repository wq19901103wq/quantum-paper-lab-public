from pathlib import Path
import json
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cirac_distributed_qc as cq


class CiracDistributedQC(unittest.TestCase):
    def test_probabilities_and_ideal(self):
        for X,n in [(100,11),(1000,93)]:
            self.assertEqual(cq.exact_n_min_ideal(X,10,1),n)
            self.assertLess(cq.cost_ratio_ideal(n,X,10,1),1)
            self.assertGreater(cq.cost_ratio_ideal(n-1,X,10,1),1)
        phase = cq.check_probabilities()
        self.assertLess(phase['max_relative'],1e-12)
        self.assertLess(phase['max_cost_abs'],1e-10)

    def test_noise_square(self):
        c = cq.cost_ratio_noisy(5,15,10,1,1.)
        self.assertAlmostEqual(cq.cost_ratio_noisy(5,15,10,1,.5),4*c)
        self.assertAlmostEqual(cq.cost_ratio_noisy(5,15,10,1,.5,.02),4*c*np.exp(.16))

    def test_linear_pair_cost_and_adjacent_nodes(self):
        rows = cq.purification()
        self.assertEqual(len(rows),204)
        for r in rows:
            if r['scheme']==2:
                self.assertEqual(r['p0'],1.5*r['s'])
            if r['lo'] is not None:
                if r['lo']>2:
                    self.assertGreaterEqual(r['before'],1)
                self.assertGreaterEqual(r['after'],1)
                self.assertLess(max(r['first'],r['last']),1)
            if r['U']==2 and r['s']==7:
                self.assertIsNone(r['lo'])
            if r['scheme']==2 and r['s']==15:
                self.assertEqual((r['lo'],r['hi']),(4,120 if r['gtc'] else 122))

    def test_figure_three(self):
        _,s = cq.comparison(json.loads((cq.BASE/'vertices.json').read_text()))
        for name in ('clean','dephasing'):
            self.assertEqual(s['fixed_'+name]['test_pass'],0)
            self.assertEqual(s['log_'+name]['test_pass'],30)
            self.assertEqual(s['eq27_'+name]['passed'],61)
        self.assertGreater(s['ps_roots']['clean'][1],s['ps_roots']['dephasing'][1])
        self.assertAlmostEqual(s['gtc_first'],.0001,places=7)
