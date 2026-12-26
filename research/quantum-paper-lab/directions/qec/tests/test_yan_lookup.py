import itertools
from pathlib import Path
import sys
import unittest

import numpy as np
import stim

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import yan_lookup as lookup


class LookupTest(unittest.TestCase):
    def test_joint_faults(self):
        dem = stim.DetectorErrorModel('error(0.04) D0 ^ D1 L0\nerror(0.02) D1\nerror(0.08) L0\nerror(0.06) D1')
        want = np.zeros(8)
        for flags in itertools.product((0, 1), repeat=4):
            prob, mask = 1., 0
            for bit, key, p in zip(flags, [7, 2, 4, 2], [.04, .02, .08, .06]):
                prob *= p if bit else 1-p
                if bit:
                    mask ^= key
            want[mask] += prob
        got = lookup.distribution(3, lookup.events(dem))
        np.testing.assert_allclose(got.ravel(), want, rtol=0, atol=1e-12)

    def test_vote_and_tie(self):
        seen, votes = lookup.vote([0, 0, 1, 2], [0, 1, 1, 0], 4)
        np.testing.assert_array_equal(seen, [True, True, True, False])
        np.testing.assert_array_equal(votes, [0, 1, -1, 0])
        p = np.array([[.10, .03, .25, .02], [.14, .25, .05, .16]])
        obs = {'demo': (np.arange(4), np.array([1, 1, 0, 1]))}
        got = lookup.evaluate(p, np.array([1, 0, 1, 0]), seen, votes, obs)
        for name, val in [('vote_mwpm', 34), ('vote_zero', 38), ('ideal', 20), ('mwpm', 76)]:
            self.assertAlmostEqual(got[name]['population_pct'], val)
        self.assertEqual(got['vote_mwpm']['demo_errors'], 1)

    def test_bit_order(self):
        np.testing.assert_array_equal(lookup.pack(np.eye(24, dtype=bool)), 1 << np.arange(24))

    def test_frozen_split(self):
        from yan_frozen import score
        p = np.array([[.12, .34], [.23, .31]])
        result = score(p, np.array([0, 0]), np.array([False, True]), np.array([1, 1]))
        self.assertAlmostEqual(result['population_pct'], 54)
        self.assertAlmostEqual(result['minus_mwpm_pp'], 8)
        self.assertAlmostEqual(result['seen_pp'], -3)
        self.assertAlmostEqual(result['novel_pp'], 11)

    def test_prefix_only_uses_past_votes(self):
        from yan_prefix import paired_votes
        p = np.array([[.10, .03, .25, .02], [.14, .25, .05, .16]])
        keys = np.array([1, 0, 1, 2, 3, 2])
        y = np.array([1, 0, 0, 1, 1, 0], dtype=bool)
        base = np.array([1, 0, 1, 0])
        for row in paired_votes(keys, y, p, base, [1, 3, 6]):
            n = row['shots']
            seen, votes = lookup.vote(keys[:n], y[:n], len(base))
            r = lookup.evaluate(p, base, seen, votes, {})
            self.assertAlmostEqual(r['vote_zero']['population_pct'], 100*p[1].sum()+row['from_zero_pp'])
            self.assertAlmostEqual(r['vote_mwpm']['population_pct'], r['mwpm']['population_pct']+row['from_mwpm_pp'])
