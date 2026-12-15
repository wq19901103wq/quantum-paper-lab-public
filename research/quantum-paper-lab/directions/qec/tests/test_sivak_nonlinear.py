"""Independent distribution and joint-fit checks."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import sivak_nonlinear as s


class NonlinearTests(unittest.TestCase):
    def test_cdf_against_exact_small_binomial(self):
        for n, p in ((20, .15), (50, .7), (3, .5), (0, .2)):
            lo, cdf, tail = s.binomial_cdf(n, p)
            exact = [math.comb(n, k)*p**k*(1-p)**(n-k) for k in range(n+1)]
            self.assertLessEqual(tail, 2e-15)
            self.assertAlmostEqual(sum(exact[:lo]), 0, delta=tail+1e-14)
            for j, value in enumerate(cdf):
                self.assertAlmostEqual(value, sum(exact[:lo+j+1]), delta=tail+1e-14)
            self.assertEqual(cdf[-1], 1)
            self.assertTrue(all(a <= b for a, b in zip(cdf, cdf[1:])))

    def test_large_sparse_moments(self):
        n, p = 100000000, 4e-6
        lo, cdf, tail = s.binomial_cdf(n, p)
        mass = [cdf[0]]+[b-a for a, b in zip(cdf, cdf[1:])]
        mean = math.fsum((lo+i)*w for i, w in enumerate(mass))
        var = math.fsum((lo+i-mean)**2*w for i, w in enumerate(mass))
        self.assertAlmostEqual(mean, n*p, places=9)
        self.assertAlmostEqual(var, n*p*(1-p), places=8)
        self.assertLess(tail, 2e-15)

    def test_endpoints(self):
        self.assertEqual(s.binomial_cdf(10, 0), (0, [1.0], 0.0))
        self.assertEqual(s.binomial_cdf(10, 1), (10, [1.0], 0.0))
        with self.assertRaises(ValueError):
            s.binomial_cdf(1, -1)

    def test_joint_regression_and_repeatability(self):
        a = s.analyze(draws=24)
        b = s.analyze(draws=24)
        self.assertEqual(a, b)
        self.assertEqual(a['independent_counts'], 226)
        self.assertEqual(a['valid_draws'], 24)
        self.assertLess(a['first_order_max_abs_error'], 1e-8)
        rows = a['comparisons']
        for index, (i, j) in enumerate(s.PAIRS, 6):
            self.assertAlmostEqual(rows[index]['mean'], rows[j]['mean']-rows[i]['mean'])
        self.assertTrue(all(row['low95'] <= row['high95'] for row in rows))
        self.assertLess(a['truncation']['joint_union_upper'], 5e-13)

    def test_percentile(self):
        self.assertEqual(s.quantile([0, 10], .025), .25)


if __name__ == '__main__':
    unittest.main()
