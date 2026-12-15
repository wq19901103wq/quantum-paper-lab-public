import itertools
import sys
import unittest
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import mmh_supply as m


class SupplyTests(unittest.TestCase):
    def test_exact_binomial(self):
        for n in range(9):
            for k in range(n+2):
                a, b = m.tail(n, k)
                expected = sum(comb(n, j)*3**j for j in range(k, n+1))
                self.assertEqual(a*4**n, expected*b)

    def test_neighborhood(self):
        groups = m.neighborhoods(5, 3)
        self.assertEqual([(a,b,k) for a,b,k,_ in groups], [(1,3,9),(2,2,1)])
        for a,b,k,ns in groups:
            for q in range(10):
                brute = sum(any((i-x)**2+(j-y)**2 <= q
                                for x in range(a,b+1) for y in range(a,b+1))
                            for i in range(5) for j in range(5))
                self.assertEqual(ns[q], brute)

    def test_conditional_cdf_exhaustive(self):
        w,h = 3,2
        groups = m.neighborhoods(w,h)
        cdf,_,(an,ad) = m.cdf_bounds(w,h,groups)
        denominator = 0
        masses = [0]*10
        for bits in itertools.product((0,1), repeat=w*w):
            if sum(bits) < h*h:
                continue
            weight = 3**sum(bits)
            denominator += weight
            x = dict(occupancy=[bits[i*w:(i+1)*w] for i in range(w)])
            q,_ = m.archived_bound(x,groups)
            for r in range(q,10):
                masses[r] += weight
        self.assertEqual(denominator*ad, an*4**(w*w))
        for q in range(10):
            self.assertLessEqual(masses[q]*m.SCALE, cdf[q]*denominator)
        self.assertEqual(cdf, sorted(cdf))
        self.assertEqual(cdf[-1], m.SCALE)

    def test_probability_display_is_outward(self):
        from decimal import Decimal
        shown = m.probability(1, 3)['upper']
        self.assertGreaterEqual(Decimal(shown)*3, 1)

    def test_convolution_and_quantization(self):
        pmf = {0:m.SCALE//4, 2:3*m.SCALE//4}
        n,d = m.convolve(pmf,2,2)
        self.assertEqual(n*16,d*7)
        cdf = [m.SCALE//4,m.SCALE//2,m.SCALE]
        self.assertEqual(sum(m.distribution(cdf,m.frames).values()),m.SCALE)
        for q in range(101):
            t = m.frames(q)
            self.assertGreaterEqual(t*t,64*q)
            if t:
                self.assertLess((t-1)**2,64*q)


if __name__ == '__main__':
    unittest.main()
