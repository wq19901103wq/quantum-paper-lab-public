"""Offline tests of MEK block marginals and continuous certificate."""
import math
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import mek_blocks as model


class BlocksTests(unittest.TestCase):
    def test_binomial_direct(self):
        for n in (0, 1, 7, 32):
            for a in (0, .13, .9, 1):
                expected = [math.comb(n, j)*a**j*(1-a)**(n-j)
                            for j in range(n+1)]
                for x, y in zip(model.binomial(n, a), expected):
                    self.assertAlmostEqual(x, y, places=14)
        self.assertAlmostEqual(sum(model.binomial(1000, .999)), 1, places=13)

    def test_mixture_exhaustive(self):
        # Two possible parent sizes, direct small Bernoulli enumeration.
        previous = [.2, 0, 0, 0, .8]
        got = model.marginal(previous, 2, .3)
        expected = [.2+.8*.7**2, .8*2*.3*.7, .8*.3**2]
        for x, y in zip(got, expected):
            self.assertAlmostEqual(x, y)
        # Mean substitution would lose the floor and change this answer.
        self.assertAlmostEqual(model.mean(got), .48)

    def test_certificate_identity(self):
        cert = model.certificate()
        b = list(map(F, cert["bernstein"]))
        self.assertTrue(all(x >= 0 for x in b))
        # Independently expand Bernstein polynomials into powers of p.
        rebuilt = [F(0)]*17
        for k, coefficient in enumerate(b):
            for j in range(17-k):
                rebuilt[k+j] += (coefficient*math.comb(16, k)*
                    math.comb(16-k, j)*(-1)**j*2**(k+j))
        self.assertEqual(rebuilt, list(map(F, cert["numerator"])))
        self.assertTrue(any(x > 0 for x in b))

    def test_blocks_and_bound(self):
        for s in model.SEQ_ORDER:
            run = model.finite(s, 1000)
            for depth, r in enumerate(run["rounds"], 1):
                self.assertEqual(r["blocks"], 2**s[:depth].count("A"))
                self.assertAlmostEqual(r["probability_sum"], 1, delta=2e-12)
                self.assertAlmostEqual(r["expectation_identity_residual"], 0, delta=2e-12)
                self.assertGreaterEqual(r["lemma_slack"], -2e-12)
                self.assertAlmostEqual(r["total_expected"],
                    r["blocks"]*model.mean(r["marginal"]), delta=2e-12)
                if r["finite_cost"] is not None:
                    self.assertGreaterEqual(r["finite_cost"]+1e-10, r["asymptotic_cost"])

    def test_original_comparisons(self):
        result = model.build((100,))
        self.assertEqual(result["table_passed"], 7)
        self.assertEqual([r["sequence"] for r in result["table"] if not r["passed"]],
                         ["AA", "AAA", "AAAA"])
        self.assertAlmostEqual(result["target"]["AA"], 27.864409762, places=8)
        self.assertAlmostEqual(result["target"]["BB"], 261.742077884, places=8)
        self.assertTrue(result["target"]["AA_meets"])
        self.assertTrue(result["target"]["BB_meets"])
        self.assertGreater(result["correlation_at_p01"]["covariance"], 0)

    def test_shared_siblings(self):
        # A produces two children with the same successful count.
        a = .7
        marginal = model.binomial(2, a)
        expected_total = sum(prob*(2*k) for k, prob in enumerate(marginal))
        self.assertAlmostEqual(expected_total, 2*model.mean(marginal))
        # Counts are perfectly correlated, despite the correct total mean.
        variance = sum(prob*(k-model.mean(marginal))**2
                       for k, prob in enumerate(marginal))
        self.assertGreater(variance, 0)
        self.assertAlmostEqual(sum(prob*(2*k-expected_total)**2
                                  for k, prob in enumerate(marginal)), 4*variance)


if __name__ == "__main__":
    unittest.main()
