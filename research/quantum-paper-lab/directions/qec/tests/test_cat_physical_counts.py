"""Run with Python 3.11 and numpy 1.26: python -m unittest discover
-s research/quantum-paper-lab/directions/qec/tests -p test_cat_physical_counts.py
"""

import itertools
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cat_physical_counts import counts, pauli_sources


def enumerate_small(inner, outer):
    """Independent brute force using binary X/Z error components."""
    n = inner * outer
    result = np.zeros((2 ** (n - 1), 4, n + 1), dtype=np.int64)
    for error in itertools.product(range(4), repeat=n):
        x = [p & 1 for p in error]
        z = [p >> 1 for p in error]
        syndrome_bits = [z[b * inner] ^ z[b * inner + j]
                         for b in range(outer) for j in range(1, inner)]
        block_x = [sum(x[b * inner:(b + 1) * inner]) % 2
                   for b in range(outer)]
        syndrome_bits += [block_x[0] ^ block_x[b] for b in range(1, outer)]
        syndrome = sum(bit << j for j, bit in enumerate(syndrome_bits))
        logical = block_x[0] | ((sum(z[::inner]) % 2) << 1)
        result[syndrome, logical, sum(p != 0 for p in error)] += 1
    return result


class PhysicalCountsTest(unittest.TestCase):
    def test_small_independent_enumeration(self):
        for inner, outer in [(1, 1), (1, 3), (3, 1), (2, 2), (2, 3), (3, 2)]:
            with self.subTest(inner=inner, outer=outer):
                np.testing.assert_array_equal(counts(inner, outer),
                                              enumerate_small(inner, outer))

    def test_physical_generators(self):
        for inner, outer in [(5, 3), (3, 5), (1, 1), (2, 3)]:
            source = pauli_sources(inner, outer)
            self.assertEqual(json.loads(json.dumps(source)), source)
            generators = source["stabilizers"]
            self.assertEqual(len(generators), inner * outer - 1)

            def anticommutes(a, b):
                return sum(p != "I" and q != "I" and p != q
                           for p, q in zip(a, b)) % 2

            for a, b in itertools.combinations(generators, 2):
                self.assertEqual(anticommutes(a, b), 0)
            for logical in [source["logical_x"], source["logical_z"]]:
                for generator in generators:
                    self.assertEqual(anticommutes(logical, generator), 0)
            self.assertEqual(anticommutes(source["logical_x"], source["logical_z"]), 1)

    def test_full_fifteen_weight_totals_and_normalization(self):
        for inner, outer in [(5, 3), (3, 5)]:
            with self.subTest(inner=inner, outer=outer):
                table = counts(inner, outer)
                self.assertEqual(table.shape, (2**14, 4, 16))
                self.assertEqual(table.dtype, np.dtype("int64"))
                self.assertTrue(np.all(table >= 0))
                np.testing.assert_array_equal(table.sum(axis=(0, 1)),
                                              [math.comb(15, w) * 3**w for w in range(16)])
                self.assertEqual(int(table.sum()), 4**15)
                self.assertEqual(table[0, 0, 0], 1)
                # Each syndrome/logical sector is a stabilizer coset.
                np.testing.assert_array_equal(table.sum(axis=2),
                                              np.full((2**14, 4), 2**14))
                for fidelity in [0.0, 0.25, 0.80952, 0.81112, 1.0]:
                    weights = np.array([fidelity**(15-w) * ((1-fidelity)/3)**w
                                        for w in range(16)])
                    self.assertAlmostEqual(float((table @ weights).sum()), 1.0, places=12)

    def test_invalid_sizes(self):
        for inner, outer in [(0, 3), (-1, 3), (4, 4)]:
            with self.assertRaises(ValueError):
                counts(inner, outer)
        with self.assertRaises(TypeError):
            counts(3.0, 5)


if __name__ == "__main__":
    unittest.main()
