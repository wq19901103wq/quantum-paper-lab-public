"""Independent checks of Smith and Smolin's two repetition-code families."""
import math
from pathlib import Path
import sys
import unittest
from fractions import Fraction as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import cat_capacity as cat
import fern_depolarizing as dep
import smith_outer as outer


class Outer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = outer.calculate()

    def test_rational_channel(self):
        for n,_,p,_ in outer.CASES:
            actual = outer.channels_exact(n,p)
            ref = dep.inner_channels(n,float(p)/3)
            self.assertTrue(all(isinstance(a,F) for a in actual[:4]))
            for a,b in zip(actual[:4],ref[:4]):
                self.assertAlmostEqual(float(a),b,places=14)
            self.assertEqual(sum(v for v,_ in actual[4])+actual[0]+actual[1],1)
            for (a,b),(v,w) in zip(actual[4],ref[4],strict=True):
                self.assertAlmostEqual(a,v,places=14)
                self.assertAlmostEqual(b,w,places=14)

    def test_short_codes_against_syndrome_enumeration(self):
        for n,_,p,_ in outer.CASES:
            for m,(a,b) in enumerate(outer.enclose(n,p,5,terms=64),1):
                info = cat.two_rate(n,m,1-float(p))*n*m*math.log(2)
                self.assertLessEqual(a/outer.SCALE-1e-13,info)
                self.assertLessEqual(info,b/outer.SCALE+1e-13)

    def test_finite_segment(self):
        for c,(n,m,p,start) in zip(self.result['certificates'],outer.CASES,strict=True):
            values = list(map(int,c['upper_nats_scaled']))
            self.assertEqual(len(values),start-1)
            self.assertEqual([k for k,v in enumerate(values,1) if v>=0],[m])
            a,b = map(int,c['positive_interval_scaled'])
            self.assertGreater(a,0)
            self.assertEqual(b,values[m-1])
            self.assertLessEqual(a,b)
            self.assertLess(int(c['largest_other_upper_scaled']),0)
            self.assertEqual(int(c['largest_other_upper_scaled']),max(v for v in values if v<0))
            self.assertEqual(c['negative_count'],start-2)

    def test_opposite_displacements_and_cutoff(self):
        t,u,*_ = outer.channels_exact(5,'0.19120146')
        exact = {(m,h):v for m,h,v in outer.bit_bounds(t,u,8)}
        cut = {(m,h):v for m,h,v in outer.bit_bounds(t,u,8,limit=3)}
        for i in range(1,9):
            self.assertLessEqual(exact[i,0],exact[i,1])
            self.assertLessEqual(cut[i,0],exact[i,0])
            if i<=3:
                self.assertEqual(cut[i,1],exact[i,1])
            else:
                self.assertNotIn((i,1),cut)
        self.assertLess(cut[8,0],exact[8,0])
        self.assertLess(exact[8,1]-exact[8,0],1000)

    def test_tail_at_both_ends(self):
        for n,_,p,start in outer.CASES:
            t = outer.tail(n,p,start)
            b,a,c = (int(t[k]) for k in ('B_lower_scaled','A_upper_scaled','abs_C_upper_scaled'))
            self.assertLessEqual(4*c,b)
            self.assertLess(8*(start+1)*a**start,3*b**start)
            self.assertLess((start+2)*a,(start+1)*b)
            with self.assertRaises(ArithmeticError):
                outer.tail(n,p,5)

    def test_central_word_event(self):
        for n,_,p,_ in outer.CASES:
            ch = dep.inner_channels(n,float(p)/3)
            t,u = ch[:2]
            w = 1-t-u
            z = 2*math.sqrt(t*u)
            for m in (1,2,5,9,41,100):
                mass = math.fsum(math.comb(m,k)*math.comb(k,k//2)*(t*u)**(k//2)*w**(m-k)
                                 for k in range(0,m+1,2))
                self.assertGreaterEqual(mass+1e-14,((w+z)**m+(w-z)**m)/(2*(m+1)))
                self.assertLessEqual(mass,dep.x_conditional_entropy(m,ch)+1e-14)

    def test_brackets_and_text(self):
        d = self.result
        self.assertFalse(d['paper_reproduced'])
        self.assertEqual(len(d['root_intervals']),38)
        self.assertTrue(all(int(r['lower_p_info_min_scaled'])>0>int(r['upper_p_info_max_scaled'])
                            for r in d['root_intervals']))
        self.assertEqual([r['within'] for r in d['comparisons']],[True,True]+[None]*36)
        self.assertTrue(d['increasing_16_to_51'])
        self.assertGreater(d['smallest_increase'],2e-7)
        self.assertLess(d['comparisons'][-1]['change_from_previous'],-3e-8)
        self.assertAlmostEqual(d['gain_over_25'],.000157775839337,places=12)

    def test_eps_baselines(self):
        diag = self.result['eps_diagnostic']
        fits = diag['common_baseline_decimals']
        self.assertEqual([k for k,v in fits.items() if v],['5'])
        self.assertLess(fits['5']['max_eps_error'],.5)
        self.assertLess(diag['raw_hash_and_rounded_codes']['max_eps_error'],.5)
        self.assertEqual(diag['duplicate_gaps_eps'],[8,3])
        self.assertIsNone(outer.calibration([(F(1),4),(F(1),6)]))
        # Even a one-micro-unit discrepancy plus both roundings cannot span 3 EPS units.
        self.assertLess(1+fits['5']['slope_range'][1]*1e-6/.0002,3)


if __name__ == '__main__':
    unittest.main()
