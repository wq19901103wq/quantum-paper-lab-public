"""Cross-check graph, stabilizer and concatenated implementations."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cat_capacity as cat
import cat_monte_carlo as mc
import cat_search as search


class ShortCodeTest(unittest.TestCase):
    def test_empty_graph_is_rotated_cat(self):
        for n in range(1, 6):
            word, counts = list(search.graph_counts([0]*n))[-1]
            self.assertEqual(word, 2**n - 1)
            rate = search.evaluator(counts)
            for f in (0., .25, .81, .82, 1.):
                self.assertAlmostEqual(rate(f), cat.single_rate(n, f), delta=1e-12)

    def test_graph_words_against_symplectic_cosets(self):
        for rows in [*search.graphs(3), [24, 20, 10, 5, 3]]:
            n = len(rows)
            generators = [(1 << i) | (row << n) for i, row in enumerate(rows)]
            for word, counts in search.graph_counts(rows):
                pivot = (word & -word).bit_length()-1
                checks = tuple(g ^ (generators[pivot] if word >> i & 1 else 0)
                               for i, g in enumerate(generators) if i != pivot)
                self.assertEqual(search.fingerprint(counts),
                                 search.fingerprint(mc.counts(n, checks)))

    def test_reject_wrong_weight_even_with_correct_coset_sizes(self):
        counts = mc.counts(2, (3,))
        counts[0, 0, 0] -= 1
        counts[0, 0, 1] += 1
        with self.assertRaises(ValueError):
            search.evaluator(counts)

    def test_five_cat_orbit(self):
        data = search.five_cat_sampling()
        self.assertEqual(data["stabilizer_spaces"], 782595)
        spaces = set()
        key = search.fingerprint(mc.counts(5, (3, 5, 9, 17)))
        for axes in itertools.product((1, 32, 33), repeat=5):
            checks = tuple(axes[0] ^ (axes[i] << i) for i in range(1, 5))
            self.assertEqual(search.fingerprint(mc.counts(5, checks)), key)
            span = {0}
            for g in checks:
                span |= {v ^ g for v in span}
            spaces.add(frozenset(span))
        self.assertEqual(len(spaces), data["cat_spaces"])
        self.assertAlmostEqual(data["miss_probability"], .28026274, places=7)

    def test_fixed_search_and_first_tie(self):
        rows = [row for n in range(1, 6) for row in search.search(n)]
        result = search.summary(rows)
        self.assertEqual(result["candidates"], sum(2**(n*(n-1)//2)*(2**n-1)
                                                   for n in range(1, 6)))
        self.assertEqual(result["profiles"], 57)
        self.assertEqual(result["sampled"], 4*4096)
        self.assertEqual(result["sampled_profiles"], 55)
        self.assertEqual(result["best_draws"], 0)
        full, sampled = result["exhaustive"], result["monte_carlo"]
        self.assertAlmostEqual(full["threshold"], .80964, delta=5e-6)
        self.assertEqual(full["threshold_profile"], "5.5")
        self.assertEqual(sampled["threshold_profile"], "3.3")
        self.assertEqual(full["rate_081_profile"], full["entropy_081_profile"])
        self.assertEqual(full["rate_081_profile"], "5.5")
        self.assertEqual(full["rate_082_profile"], "1.1")
        self.assertEqual(full["entropy_082_profile"], "5.36")
        self.assertGreater(full["rate_082"], cat.single_rate(5, .82))
        self.assertLess(full["entropy_082"], 1-5*cat.single_rate(5, .82))
        # At n=5 the first equally good sample is not first in graph order.
        five = search.summary([r for r in rows if r["n"] == 5])
        self.assertEqual(five["monte_carlo"]["threshold_profile"], "5.10")

    def test_physical_rates_against_grouped(self):
        for inner, outer, ref in [(3, 5, .81112), (5, 3, .80952)]:
            result = search.physical(inner, outer, ref)
            for key in ("threshold_minus_grouped", "rate_minus_grouped_at_root",
                        "rate_minus_grouped_at_paper", "rate_at_root"):
                self.assertAlmostEqual(result[key], 0., delta=1e-12)
            self.assertEqual(result["within_tolerance"], inner == 5)
