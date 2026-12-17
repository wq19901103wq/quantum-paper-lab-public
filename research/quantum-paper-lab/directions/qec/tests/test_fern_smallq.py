import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_smallq as sq


class TestSmallQ(unittest.TestCase):
    def test_direct_hashing(self):
        for z in (.01,.005,.002,.001):
            x,n=sq.finite(z,1)
            self.assertEqual(n,1)
            self.assertAlmostEqual(sq.h(x)+sq.h(z),1.,places=12)
            self.assertAlmostEqual(sq.entropy(x,z,n),1.,places=12)

    def test_all_lengths(self):
        for z, winner in zip((.01,.005,.002,.001),(107,217,549,1101)):
            r=sq.row(z)
            self.assertEqual(r['best_length'],winner)
            self.assertTrue(r['infinite_pass'])
            self.assertGreater(r['gain_pp'],0)
            limits=sq.single.thresholds(r['best_qx'])
            self.assertEqual(len(limits),1500)
            self.assertEqual(limits.argmax()+1,winner)
            for n in (winner-1,winner+1,r['paper_length']):
                self.assertGreater(sq.entropy(r['best_qx'],z,n),1.)

    def test_fixed_channel(self):
        self.assertGreater(sq.entropy(.457,.001,500),1.)
        self.assertLess(sq.entropy(.457,.001,1101),1.)

    def test_independent_order(self):
        for z in (1e-5,1e-7,1e-9):
            x=(1-math.sqrt(-math.expm1(4*math.log1p(-2*z))))/2
            eps=.5-x*(1-z)
            for p in (x*z,(1-x)*z):
                self.assertLess(abs(p/eps**2-.25),math.sqrt(z))
        self.assertRaises(ValueError,sq.bisect,lambda x:x*x+1,0,1)

    def test_normal_diagnostic(self):
        for step in (.01,.025):
            result=sq.normal(step)
            self.assertAlmostEqual(result['t'],1.103995239,places=8)
            self.assertAlmostEqual(result['a'],1.359558641,places=8)
            self.assertLess(result['a'],result['at_paper_t'])
