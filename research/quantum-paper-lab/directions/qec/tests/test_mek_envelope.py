import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mek_envelope as m


class EnvelopeTests(unittest.TestCase):
    def test_tiny_probability_against_rational_formula(self):
        with localcontext() as ctx:
            ctx.prec = 100
            p = Fraction(1,10**50)
            z = 1-2*p
            acc = (1+15*z**8)/16
            exact = (1-15*z**7+15*z**8-z**15)/(32*acc)
            want = Decimal(exact.numerator)/Decimal(exact.denominator)
            actual,_ = m.step(Decimal('1e-50'),'B')
            self.assertGreater(actual,0)
            self.assertLess(abs(actual/want-1),Decimal('1e-95'))

    def test_all_inputs_against_unpruned_search(self):
        with localcontext() as ctx:
            ctx.prec = 100
            with (m.DATA/'figure6.csv').open() as f:
                ps = {Decimal(r['p']) for r in csv.DictReader(f)}
            self.assertEqual(len(ps),83)
            for p in sorted(ps):
                paths,status = m.search(p)
                self.assertTrue(status['complete'])
                # Exhaust all strings through seven rounds independently.
                self.assertGreater(Decimal(5)**8,Decimal(status['ceiling']))
                brute = {'':(p,Decimal(1))}
                for depth in range(7):
                    for s,(e,c) in list(brute.items()):
                        if len(s)==depth:
                            for a in 'AB':
                                q,mult = m.step(e,a)
                                brute[s+a] = q,c*mult
                rows,_ = m.envelope(p)
                self.assertEqual(Decimal(rows[0]['lower']),m.LOW)
                self.assertEqual(Decimal(rows[-1]['upper']),1)
                for i,r in enumerate(rows):
                    lower,upper = Decimal(r['lower']),Decimal(r['upper'])
                    for goal in (lower,(lower+upper)/2):
                        b = m.best(brute,goal)
                        self.assertEqual(b[0] or 'none',r['sequence'])
                        self.assertEqual(b[2],Decimal(r['cost']))
                    if i:
                        self.assertEqual(rows[i-1]['upper'],r['lower'])
                    self.assertEqual(r['strict_cheaper'],r['paper_cost'] is not None and
                                     Decimal(r['cost'])<Decimal(r['paper_cost']))

    def test_figure7_archived_frontier_and_values(self):
        with localcontext() as ctx:
            ctx.prec = 100
            rows,status = m.envelope(Decimal('.01'),Decimal('1e-25'),Decimal('.1'))
            self.assertTrue(status['complete'])
            self.assertEqual(len(rows),16)
            self.assertEqual(sum(r['strict_cheaper'] for r in rows),6)
            with (m.DATA/'optimal.csv').open() as f:
                archive = list(csv.DictReader(f))
            self.assertEqual([r['sequence'] for r in reversed(rows)],
                             [r['sequence'] for r in archive])
            for a in archive:
                e,c = m.schedule('' if a['sequence']=='none' else a['sequence'],Decimal('.01'))
                self.assertLess(abs(e/Decimal(a['error'])-1),Decimal('3e-15'))
                self.assertLess(abs(c-Decimal(a['cost'])),Decimal('1e-11'))

    def test_precision_and_budget_failure(self):
        def calculate(precision):
            with localcontext() as ctx:
                ctx.prec = precision
                return m.envelope(Decimal('.03162277660168379'))[0]
        a,b = calculate(100),calculate(160)
        self.assertEqual([(r['sequence'],r['paper_sequence']) for r in a],
                         [(r['sequence'],r['paper_sequence']) for r in b])
        for x,y in zip(a,b):
            with localcontext() as ctx:
                ctx.prec = 160
                self.assertLess(abs(Decimal(x['lower'])/Decimal(y['lower'])-1),Decimal('1e-95'))
        old = m.MAX_NODES
        try:
            m.MAX_NODES = 1
            self.assertFalse(m.search(Decimal('.01'))[1]['complete'])
        finally:
            m.MAX_NODES = old


if __name__ == '__main__':
    unittest.main()
