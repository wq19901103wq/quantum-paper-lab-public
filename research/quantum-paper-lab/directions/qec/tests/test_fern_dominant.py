"""Checks for the X-dominated channel in Fern and Whaley Table I."""
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_adaptive as ad
import fern_dominant as dom


class Dominant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = dom.calculate()

    def test_untreated_channel(self):
        p = D('.49624104827446758')
        channel = dom.channel(p)
        self.assertEqual(sum(channel),1)
        self.assertEqual(channel[1:],(p,D('1e-6'),D('1e-6')))
        self.assertAlmostEqual(ad.shannon(list(map(float,channel))),1,places=14)

    def test_perfect_syndrome_classes(self):
        with localcontext() as ctx:
            ctx.prec = 52
            p = D('.496')+D(1)/997
            raw = dom.inner_rows(p,'F')
            self.assertEqual(len(raw),16)
            self.assertEqual(sorted(dom.Counter(raw).values()),[1,5,5,5])
            self.assertLess(abs(sum(map(sum,raw))-1),D('1e-48'))
            other = ad.enumerate_joint('five',tuple(map(float,dom.channel(p))))
            for a,b in zip(raw,other,strict=True):
                for x,y in zip(a,b,strict=True):
                    self.assertAlmostEqual(float(x),y,places=14)

    def test_uncompressed_five(self):
        p = self.data['roots']['FF']['percent']
        rows = dom.inner_rows(D(p)/100,'F')
        counts = dom.Counter(rows)
        cases = [(float(n*sum(v)),[float(t/sum(v)) for t in v]) for v,n in counts.items()]
        h = math.fsum(math.prod(cases[j][0] for j in ids)*ad.outer_orbit_entropy('five',cases,ids)
                      for ids in itertools.product(range(4),repeat=5))
        self.assertAlmostEqual(h,1,places=13)

    def test_composed_bit_repetition(self):
        with localcontext() as ctx:
            ctx.prec = 52
            p = D('.4966961385')
            twice = dom.information(dom.outer_rows(dom.inner_rows(p,'B'),'B'))
            self.assertLess(abs(twice-dom.rate('BB',p)),D('1e-47'))
            self.assertGreater(twice,0)
            self.assertLess(dom.rate('BP',p),0)
            self.assertLess(dom.rate('PB',p),0)
            with self.assertRaises(ValueError):
                dom.rate('BPBP',p)

    def test_codes_and_brackets(self):
        for item in self.data['roots'].values():
            self.assertGreater(D(item['below_nats']),0)
            self.assertLess(D(item['above_nats']),0)
        for code,answer in [('FF','49.669610464768'),('BP','48.770065305817'),
                            ('BB','49.669618073819'),('PB','48.284472950760')]:
            self.assertLess(abs(D(self.data['roots'][code]['percent'])-D(answer)),D('6e-13'))

    def test_alternatives_never_counted(self):
        main = [r for r in self.data['comparisons'] if r['primary']]
        self.assertEqual([r['within'] for r in main],[True,True,True,True,False,False])
        self.assertEqual(self.data['passed_cells'],4)
        self.assertFalse(self.data['paper_reproduced'])
        self.assertEqual([r['code'] for r in self.data['comparisons'] if r['within'] and not r['primary']],['B'])
        self.assertEqual(main[-1]['relation'],'<')
        self.assertLess(D(main[-1]['delta_pp']),-1)

    def test_phase_bounds_and_moments(self):
        c = self.data['BPBP']
        self.assertGreater(c['lower_p']['bit_deficit_lower'],c['lower_p']['phase_entropy_upper'])
        self.assertLess(c['upper_p']['bit_deficit_upper'],c['upper_p']['phase_entropy_lower'])
        self.assertLess(c['lower_p']['phase_entropy_upper'],3.2e-54)
        self.assertGreater(c['upper_p']['phase_entropy_lower'],1.3e-54)
        for p in (F(483,1000),F(4842,10000)):
            self.assertLess(dom.bit_moment(p,False),dom.bit_moment(p,True))
        for a,b in itertools.product((F(0),F(1,7),F(3,4),F(99,100)),repeat=2):
            merged = (a+b-2*a*b)/(1-a*b)
            self.assertLessEqual(merged,a+b)
            if a+b:
                self.assertGreaterEqual(merged,(a+b)**2/(a+b+2*a*b))

    def test_pair_entropy_bound(self):
        for x,y in itertools.product((1,2,7,16,127,128,10**60),repeat=2):
            l,h = sorted((x,y))
            d = h.bit_length()-l.bit_length()
            actual = (l*math.log1p(h/l)+h*math.log1p(l/h))/math.log(2)
            self.assertLessEqual(l*max(2,d),actual*(1+1e-14))
            self.assertGreaterEqual(l*(d+4),actual)


if __name__=='__main__':
    unittest.main()
