"""Check each threshold by a closed form independent of the root routine."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_upper as upper


class Upper(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = upper.calculate()

    def test_roots(self):
        for i,x in enumerate((1/12,(1-1/math.sqrt(2))/2,1/6)):
            self.assertAlmostEqual(self.data['comparisons'][2*i]['local'],100*x,places=12)
            self.assertLess(upper.residual(i,x-1e-9),0)
            self.assertGreater(upper.residual(i,x+1e-9),0)

    def test_entropies(self):
        def h(p):
            return -p*math.log2(p)-(1-p)*math.log2(1-p)
        for i,v in enumerate((h(.25)+.25*math.log2(3),2*h((1-1/math.sqrt(2))/2),h(1/3)+1/3)):
            self.assertAlmostEqual(self.data['comparisons'][2*i+1]['local'],v,places=14)

    def test_rounding_and_scope(self):
        self.assertEqual(self.data['upper_passed'],6)
        self.assertFalse(self.data['paper_reproduced'])
        self.assertFalse(self.data['lower_simulated'])
        self.assertEqual([r['tolerance'] for r in self.data['comparisons']],[5e-5,5e-6]*3)
        for r in self.data['printed_lower_diagnostic']:
            a,b = r['endpoint_entropies']
            self.assertLess(a,r['substitution'])
            self.assertLess(r['substitution'],b)
            self.assertTrue(r['overlap'])


if __name__=='__main__':
    unittest.main()
