"""Independent direct ordered-phase/labelled-subset checks."""

import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import neutral_sampling as sampling


class SamplingTests(unittest.TestCase):
    def test_small_exact_labelled_weights(self):
        k, n = 2, 3
        # Artificial losses depend on counts, so unequal-phase subsets matter.
        table = {}
        for m in range(1, n + 1):
            for nodes in itertools.product(range(k), repeat=m):
                c = tuple(nodes.count(i) for i in range(k))
                table[m, c] = (c[0] + 3 * c[1]) ** 2 / 100
        direct = []
        for phases in itertools.product(range(k), repeat=n):
            losses = []
            for mask in range(2**n):
                active = [phases[i] for i in range(n) if mask & (1 << i)]
                c = tuple(active.count(i) for i in range(k))
                losses.append(table[len(active), c] if active else 0.0)
            direct.append(math.fsum(losses) / 2**n)
        rows = sampling.distribution(k, n, table)
        expected_weights = {(3, 0): 1, (2, 1): 3, (1, 2): 3, (0, 3): 1}
        self.assertEqual({c: w for _, w, c in rows}, expected_weights)
        expanded = sorted(x for x, w, _ in rows for _ in range(w))
        for x, y in zip(sorted(direct), expanded):
            self.assertAlmostEqual(x, y, places=15)
        s = sampling.summarize(rows, 8, 0.0, 0.1)
        mean = math.fsum(direct) / 8
        self.assertAlmostEqual(s["mean"], mean, places=15)
        self.assertAlmostEqual(
            s["variance"], math.fsum((v - mean) ** 2 for v in direct) / 8, places=15
        )

    def test_archived_means(self):
        data = sampling.archive.load_source()
        for model in sampling.archive.MODELS:
            table, means = sampling.archive.loss_table(data, model, "fine")
            for n in sampling.archive.N_RANGE:
                rows = sampling.distribution(6, n, table)
                self.assertEqual(sum(w for _, w, _ in rows), 6**n)
                value = math.fsum(x * w for x, w, _ in rows) / 6**n
                self.assertAlmostEqual(value, means[str(n)], places=14)
                self.assertTrue(all(0 <= x <= 1 for x, _, _ in rows))

    def test_probability_and_interval_edges(self):
        rows = [(0.0, 1, (1, 0)), (1.0, 1, (0, 1))]
        p = sampling.mean_probabilities(
            rows, 2, 1, 0.5, 0.01, sampling.random.Random(7), trials=100
        )
        self.assertEqual(p["1"]["probability"], 0.0)
        self.assertTrue(0 < p["4"]["probability"] < 1)
        self.assertEqual(sampling.kl_interval(0, 100)[0], 0.0)
        self.assertEqual(sampling.kl_interval(100, 100)[1], 1.0)
        expected = 1 - (sampling.ALPHA / 2) ** (1 / 100)
        self.assertAlmostEqual(sampling.kl_interval(0, 100)[1], expected)
        self.assertEqual(
            sampling.mean_probabilities(
                rows, 2, 1, 2.0, 0.01, sampling.random.Random(7), 100
            )["100"]["interval"],
            [0.0, 0.0],
        )

    def test_nested_differs_from_independent(self):
        # All-zero prefixes are nested: joint probability 1/32,
        # whereas fresh independent draws give 2**(-2-3-4-5).
        from unittest.mock import patch

        with patch.object(
            sampling, "configuration_loss", side_effect=lambda c, t: int(c[1] > 0)
        ):
            refs = {str(n): 0.0 for n in sampling.archive.N_RANGE}
            result = sampling.nested_single(2, {}, refs, 0.0)
        brute = (
            sum(
                all(sum(x[:n]) == 0 for n in (2, 3, 4, 5))
                for x in itertools.product(range(2), repeat=5)
            )
            / 32
        )
        self.assertEqual(result["probability"], brute)
        self.assertEqual(brute, 1 / 32)
        self.assertNotEqual(brute, 2 ** (-14))


if __name__ == "__main__":
    unittest.main()
