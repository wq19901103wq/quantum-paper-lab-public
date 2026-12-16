"""Independent comparisons for Fern & Whaley Fig. 5."""
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cat_capacity as cat
import fern_envelope as env
import fern_whaley as fw
import numpy as np


def enumerate_errors(n,a,b):
    """Enumerate all physical I, Z, X, Y words without using binomial terms."""
    channel = (1-2*a-b,a,a,b)
    flags = defaultdict(lambda: [0.]*4)
    for word in itertools.product(range(4),repeat=n):
        syndrome = tuple((x^word[0])>>1 for x in word[1:])
        logical = (word[0]&2)+(sum(word)&1)
        flags[syndrome][logical] += math.prod(channel[x] for x in word)
    return cat.conditional_information((1,row) for row in flags.values())*math.log(2)


class Envelope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = env.calculate()

    def test_exact_short_words(self):
        for a,b in ((.03,.17),(.01,.01),(.111,0.),(.093,.009),(.0036,.382)):
            values = env.Repetition(range(1,6)).info(a,b)
            for n,v in enumerate(values,1):
                self.assertAlmostEqual(v,enumerate_errors(n,a,b),delta=2e-14)

    def test_table_iii_and_hashing(self):
        roots = env.Repetition(range(1,10)).roots(0.)
        for n,x in enumerate(roots,1):
            self.assertAlmostEqual(x*100,fw.finite_threshold(n,2),delta=2e-11)
        self.assertGreater(roots[0],max(roots[1:]))
        self.assertEqual(env.winner(roots)[0],5)
        for r in self.data['comparisons']:
            if r['line']=='hashing':
                a,b = r['local_p1'],r['p2']
                self.assertAlmostEqual(cat.entropy([1-2*a-b,a,b,a]),1.,delta=1e-12)

    def test_long_code_sign(self):
        for b in (0.,.12,.382,.49):
            codes = env.Repetition([149,150])
            roots = codes.roots(b)
            self.assertTrue(np.all(codes.info(roots-1e-11,b)>0))
            self.assertTrue(np.all(codes.info(roots+1e-11,b)<0))
            if b==0:
                bit,phase = codes.components(roots,b)
                self.assertTrue(np.all((0<phase)&(phase<1e-20)))
                np.testing.assert_allclose(bit,phase,rtol=1e-10,atol=0.)

    def test_common_endpoint(self):
        c = env.Repetition(range(1,151))
        self.assertEqual(env.winner(c.roots(.5)),(None,0.,None))
        np.testing.assert_allclose(c.info(0.,.5),0.,atol=2e-15)
        with self.assertRaises(ValueError):
            c.roots(.51)

    def test_grid_and_coordinates(self):
        ref = json.loads((env.ROOT/'vertices.json').read_text())
        self.assertEqual(ref['marker'],[5511,920])
        self.assertEqual(ref['hashing'][0],[1140,4585])
        self.assertEqual(ref['code'][0],[1140,4578])
        self.assertEqual(self.data['off_grid'],[56,65,74,83,92])
        for line in ('hashing','code'):
            self.assertEqual(ref[line][-1],[6860,800])
            for grid in ('uniform','eps'):
                stats = self.data['scores'][grid][line]
                self.assertEqual(stats['count'],100)
                self.assertEqual(stats['half_width'],100)
                self.assertLess(stats['rounded'],100)
        self.assertEqual([self.data['scores']['eps'][line]['rounded']
                          for line in ('hashing','code')],[82,81])
        self.assertFalse(self.data['paper_reproduced'])

    def test_selection_at_every_vertex(self):
        for grid in ('eps','uniform'):
            cases = [r for r in self.data['comparisons'] if r['grid']==grid and r['line']=='code']
            self.assertEqual(min(r['n'] for r in cases[:-1]),5)
            self.assertEqual([r['n'] for r in cases[75:77]],[141,150])
            self.assertGreater(min(r['lead'] for r in cases[:-1]),4e-10)
            self.assertTrue(all(r['n']==150 for r in cases[76:-1]))
            self.assertIsNone(cases[-1]['n'])

    def test_marker_is_not_first_excluded_length(self):
        center,right,first,second = self.data['marker']
        self.assertEqual(center['best_through_231'],[150])
        self.assertEqual(right['best_through_231'],[150])
        self.assertGreater(right['dx_eps'],.5)
        self.assertAlmostEqual(center['p1'],.003608793332143,delta=2e-14)
        self.assertEqual(first['best_through_231'],[149,150])
        self.assertEqual(second['best_through_231'],[150,151])
        self.assertTrue(first['within'])
        self.assertFalse(second['within'])
        self.assertAlmostEqual(first['dx_eps'],-.147905,delta=.00001)
        self.assertAlmostEqual(second['dx_eps'],4.286122,delta=.00001)

    def test_both_tail_parities(self):
        codes = env.Repetition([230,231,232,233])
        for m in self.data['marker']:
            bit,phase = codes.components(m['p1'],m['p2'])
            self.assertTrue(np.all(bit>phase))
            self.assertGreater(m['tail_ratio'],1)
            self.assertTrue(np.all(bit[2:]/phase[2:]>m['tail_ratio']*bit[:2]/phase[:2]))


if __name__=='__main__':
    unittest.main()
