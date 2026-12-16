"""Fern and Whaley Table IV, thresholds and unbounded outer lengths."""
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cat_capacity as cat
import fern_depolarizing as dep
import fern_outer as outer


class TableIV(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = outer.calculate()
        cls.cases = cls.result['certificates']

    def test_directed_roots(self):
        for x in (F(0),F(1,3),F(9,16),F(5,7),F(1)):
            y = outer.floor_sqrt(x)
            self.assertLessEqual(y*y,x*outer.SCALE**2)
            self.assertGreater((y+1)**2,x*outer.SCALE**2)

    def test_small_codes(self):
        for n in outer.PLAN:
            p = F(19,100)
            ch = outer.channels_exact(n,p)
            for m in (1,2,3):
                low,high = outer.interval(ch,m,64)
                estimate = cat.two_rate(n,m,1-float(p))*math.log(2)*n*m
                self.assertLessEqual(low/outer.SCALE-1e-13,estimate)
                self.assertLessEqual(estimate,high/outer.SCALE+1e-13)

    def test_even_and_odd_central_weights(self):
        for n in outer.PLAN:
            ch = dep.inner_channels(n,.063)
            t,u = ch[:2]
            w = sum(a for a,_ in ch[4])
            if n==1:
                self.assertEqual(w,0)
            x = u/(t+u)
            h = -x*math.log2(x)-(1-x)*math.log2(1-x)
            for m in (1,2,3,6,9,18,29):
                central = math.fsum(math.comb(m,k)*w**(m-k)*math.comb(k,k//2)
                                    *(t*u)**(k//2)*((t+u)*h if k%2 else 1)
                                    for k in range(m+1))
                lower = math.sqrt(u/t)*(w+2*math.sqrt(t*u))**m/(m+1)
                self.assertGreater(central,0)
                self.assertLessEqual(lower,central+1e-14)
                self.assertLessEqual(central,dep.x_conditional_entropy(m,ch)+1e-14)

    def test_all_lengths_and_paper(self):
        rows = self.result['comparisons']
        self.assertEqual([r['n1'] for r in rows],list(range(1,9)))
        self.assertEqual([r['paper_percent'] for r in rows],
                         [6.34520293,6.28410724,6.36189692,6.32983488,
                          6.37338273,6.34136778,6.36907054,6.34112748])
        self.assertEqual([r['best_n2'] for r in rows],[5,1,19,1,51,11,133,38])
        self.assertEqual(self.result['new_finite_checks'],13874)
        for r,c in zip(rows,self.cases,strict=True):
            self.assertEqual(r['best_n2'],r['paper_n2'])
            self.assertLessEqual(abs(r['delta_pp']),5e-9)
            self.assertTrue(r['within'])
            self.assertEqual(r['finite_others'],r['tail_from']-2)
            self.assertLess(c['tail']['ratio_approx'],1)
            if not r['reused']:
                p = F(str(r['paper_percent']))
                self.assertEqual(F(c['lower_total_p']),3*(p-outer.TOLERANCE)/100)
                self.assertEqual(F(c['upper_total_p']),3*(p+outer.TOLERANCE)/100)
                self.assertLess(int(c['finite']['largest_upper_scaled']),0)
                self.assertGreater(int(c['finite']['winner_interval_scaled'][0]),0)
                self.assertLess(int(c['upper_endpoint_interval_scaled'][1]),0)

    def test_insufficient_tail_cutoff(self):
        for c in self.cases:
            if c['inner'] in outer.PLAN:
                ch = outer.channels_exact(c['inner'],c['lower_total_p'])
                with self.assertRaises(ArithmeticError):
                    outer.exclude_tail(ch,161 if c['inner']>=4 else 2)

    def test_neighbors(self):
        self.assertIn(10,self.cases[5]['finite']['refined_with_512'])
        c = self.cases[6]
        self.assertEqual(c['outer'],133)
        for m in (132,134):
            bound = int(c['finite']['adjacent_upper_scaled'][str(m)])
            self.assertLess(bound,0)
            ch = outer.channels_exact(7,c['lower_total_p'])
            self.assertLessEqual(outer.interval(ch,m,256)[1],bound)

    def test_reject_inconsistent_archive(self):
        for n,m,p in ((3,19,'6.36189692'),(5,51,'6.37338273')):
            for key in ('sign','point','tail'):
                old = json.loads((outer.ROOT/'smith-outer-20261217/metrics.json').read_text())
                c = next(x for x in old['certificates'] if x['inner']==n)
                if key=='sign':
                    c['upper_nats_scaled'][0]='0'
                elif key=='point':
                    c['total_p']='0.01'
                else:
                    c['tail']['A_upper_scaled']=c['tail']['B_lower_scaled']
                with self.assertRaises(ValueError):
                    outer.reuse(n,m,F(p),old)

    def test_hashing_is_separate(self):
        self.assertEqual(self.result['table_rows_within'],8)
        self.assertFalse(self.result['paper_reproduced'])
        self.assertFalse(self.result['baseline']['within'])
        self.assertLess(self.result['baseline']['delta_pp'],-1.99e-6)


if __name__ == '__main__':
    unittest.main()
