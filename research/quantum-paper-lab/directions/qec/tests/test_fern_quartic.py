from decimal import Decimal as D, localcontext
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_quartic as sim
from fern_row import decimal_fixed_root


def reduced(e,c):
    # The three small entries have equal magnitude. Track only that magnitude.
    with localcontext() as ctx:
        ctx.prec=65
        a=decimal_fixed_root()+c*e**4
        r=e
        for level in range(1,321):
            a,r=(a*(a*a*(7-3*a**4-63*r**4)+126*r**6)/4,
                 abs(r*(r*r*(7-45*r**4-21*a**4)+126*a*a*r**4)/4))
            if r<=D('1e-12') and min(abs(a),abs(a-1))<=D('1e-12'):
                return int(a>D('.5')),level
        raise ArithmeticError('no convergence')


class TestQuartic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics=sim.calculate()

    def test_fixed_point_and_derivative(self):
        with localcontext() as ctx:
            ctx.prec=80
            x,c4,c6=sim.constants()
            self.assertLess(abs(decimal_fixed_root()-x),D('1e-68'))
            k=21*(x**2-x**6)/4
            self.assertLess(abs(4*k*c4-63*x**3),D('1e-70'))
            self.assertLess(abs(2*k*c6+63*x),D('1e-70'))

    def test_exponents_and_printed_value(self):
        d=self.metrics
        self.assertTrue(d['power_pass'] and d['formula_pass'])
        self.assertFalse(d['printed_pass'])
        self.assertFalse(d['paper_reproduced'])
        self.assertEqual(len(d['comparisons']),9)
        last=d['comparisons'][-1]
        self.assertLess(abs(D(last['next_coefficient'])-D(d['next_term'])),D('1e-8'))

    def test_reduced_map(self):
        for row in self.metrics['comparisons']:
            e=D(row['epsilon'])
            for name,c in [('printed',sim.PRINTED),('seven',D(7))]:
                self.assertEqual(reduced(e,c),(row[name],row[name+'_level']))
            self.assertEqual((row['below'],row['above'],row['seven']),(0,1,1))
        self.assertEqual(reduced(D('.001'),sim.PRINTED),(1,82))
        self.assertEqual(reduced(D('.0005'),sim.PRINTED),(0,81))

    def test_physical_domain(self):
        x=sim.constants()[0]
        for e in sim.GRID:
            self.assertLess(sim.initial(x,e,D(7))[0]+D(3).sqrt()*e,1)
        self.assertRaises(ValueError,sim.initial,x,D('.3'),D(7))
