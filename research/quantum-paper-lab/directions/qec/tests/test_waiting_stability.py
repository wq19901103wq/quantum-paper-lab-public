"""Test paired statistics against explicit small experiments."""
import itertools
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from waiting_stability import repeat_probabilities, summary


class WaitingStabilityTest(unittest.TestCase):
    def test_repeated_sign_probabilities_by_enumeration(self):
        n, repair, harm = 4, 0.21, 0.12
        expected = dict(positive=0.0, zero=0.0, negative=0.0)
        probabilities = {-1: harm, 0: 1-repair-harm, 1: repair}
        for events in itertools.product((-1, 0, 1), repeat=n):
            key = "positive" if sum(events) > 0 else "negative" if sum(events) < 0 else "zero"
            expected[key] += np.prod([probabilities[e] for e in events])
        actual = repeat_probabilities(n, repair, harm)
        for key in expected:
            self.assertAlmostEqual(expected[key], actual[key], places=13)
        self.assertLess(actual['omitted_mass'], 1e-12)

    def test_same_marginal_rates_different_pairing(self):
        # Equal 60%/40% marginals can mean two repairs or six repairs/four harms.
        a = np.array([1.]*6+[0.]*4)
        matched = summary(a, np.array([1.]*4+[0.]*6))
        crossed = summary(a, np.array([0.]*6+[1.]*4))
        self.assertAlmostEqual(matched['paired']['ler_reduction'], crossed['paired']['ler_reduction'])
        self.assertLess(matched['paired']['normal95'][1], crossed['paired']['normal95'][1])
        # For two discordant repairs, exact two-sided Binomial(2, 1/2) p=1/2.
        self.assertEqual(matched['paired']['mcnemar_exact_two_sided_p'], 0.5)

    def test_no_disagreement_and_symmetric_model(self):
        zeros = np.zeros(20)
        self.assertEqual(summary(zeros, zeros)['paired']['mcnemar_exact_two_sided_p'], 1)
        self.assertEqual(repeat_probabilities(20, 0, 0)['zero'], 1)
        result = repeat_probabilities(20000, 0.002, 0.002)
        self.assertAlmostEqual(result['positive'], result['negative'])
        self.assertAlmostEqual(result['positive']+result['zero']+result['negative']+result['omitted_mass'], 1)


if __name__ == '__main__':
    unittest.main()
