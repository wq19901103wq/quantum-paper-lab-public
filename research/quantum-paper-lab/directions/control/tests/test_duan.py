"""Cross-check threshold detection against enumeration and combinatorics."""

import sys
import unittest
from fractions import Fraction
from itertools import product
from math import comb, perm
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from duan import distinct_counts, probabilities, examples, pair_rows, TOL, packet  # noqa: E402


class DetectionTest(unittest.TestCase):
    def test_detector_patterns_including_loss(self):
        # One extra symbol models loss with probability 1/(2M+1).
        for n, m in [(2, 1), (3, 2), (4, 2), (5, 2), (4, 3)]:
            bins = [0] * (n + 1)
            for event in product(range(2 * m + 1), repeat=n):
                hits = set(event) - {2 * m}
                if len(hits) == n:
                    bins[sum(i < m for i in hits)] += 1
            actual = probabilities(n, m, Fraction(2 * m, 2 * m + 1))[-1]
            self.assertEqual([Fraction(c, (2 * m + 1) ** n) for c in bins], actual)

    def test_ordering_and_conservation(self):
        for m in (1, 2, 10, 50):
            for n in range(1, 12):
                counts, si, succ, printed, direct = probabilities(n, m, "0.7")
                self.assertEqual(
                    counts,
                    [comb(n, k) * perm(m, k) * perm(m, n - k) for k in range(n + 1)],
                )
                self.assertEqual(sum(counts), si * (2 * m) ** n)
                self.assertEqual(sum(printed), succ)
                self.assertEqual(sum(direct), succ)
                self.assertEqual(direct, direct[::-1])

    def test_minimal_case(self):
        _, si, _, printed, direct = probabilities(2, 1, 1)
        self.assertEqual(si, Fraction(1, 2))
        self.assertEqual(printed, [Fraction(1, 8), Fraction(1, 4), Fraction(1, 8)])
        self.assertEqual(direct, [0, Fraction(1, 2), 0])

    def test_text_and_analytic_checks_are_separate(self):
        (ten, five), rows = examples()
        self.assertEqual(len(rows), 17)
        self.assertTrue(all(not r["match"] for r in rows))
        for key in ("printed", "counted"):
            for metric in ("en", "trials"):
                self.assertTrue(ten[f"{key}_{metric}_ok"])
                self.assertFalse(five[f"{key}_{metric}_ok"])
        self.assertEqual(five["printed_en"], 0.00017442)
        self.assertEqual(five["counted_en"], 0.00018)
        self.assertEqual(five["counted_success"], 0.000186048)

    def test_all_readouts(self):
        rows = pair_rows()
        self.assertEqual(len(rows), 36)
        for row in rows:
            self.assertLessEqual(abs(row["delta"]), TOL)
            self.assertLessEqual(abs(row["total"] - 4 * row["probability"]), TOL)

    def test_scaled_packet(self):
        a, b = packet(1.0), packet(0.37)
        self.assertGreater(max(a), 0.01)
        self.assertLess(max(abs(a - b)), TOL)

    def test_boundaries(self):
        self.assertEqual(distinct_counts(3, 1), [0] * 4)
        self.assertEqual(probabilities(3, 2, 0)[-1], [0] * 4)
        for args in [(0, 2, 1), (2, 0, 1), (2, 1, 1.01), (2, 1, -0.1)]:
            with self.assertRaises(ValueError):
                probabilities(*args)
