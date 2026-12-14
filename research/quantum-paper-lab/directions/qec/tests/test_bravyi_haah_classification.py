"""Independent checks of the distance bound in Bravyi–Haah Appendix B."""

from itertools import combinations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bravyi_haah_classification import (
    classify, matrices, residual_masks, shortened_distance, small_checks,
)


class ShorteningTests(unittest.TestCase):
    def test_every_single_shortening(self):
        result = classify()
        self.assertEqual(result["n47_counts_by_distance"], {"1": 3, "3": 477})
        # Weight 1 after shortening iff the deleted column has a duplicate.
        generators = matrices()
        for row in result["maximal_48"]:
            key = row["dimension"], row["id"]
            cols = [tuple(x >> i & 1 for x in generators[key]) for i in range(48)]
            d1 = [i for i, c in enumerate(cols) if cols.count(c) > 1]
            self.assertEqual(row["d1_deleted_bits_0_based"], d1)
            self.assertEqual(row["d3_count"], 48 - len(d1))
            # A four-column dependence through i leaves a triple after shortening i.
            labels = [sum(v << j for j, v in enumerate(col)) for col in cols]
            for i, col in enumerate(labels):
                if i not in d1:
                    others = labels[:i] + labels[i + 1:]
                    self.assertTrue(any(a ^ b ^ c == col for a, b, c in combinations(others, 3)))
            self.assertEqual(row["all_ones_in_span"], key != (9, 1))

    def test_triangular_exception_by_direct_codeword_filtering(self):
        rows = matrices()[9, 1]
        basis = small_checks(rows)
        masks = set(residual_masks(basis))
        self.assertEqual(len(basis), 38)
        self.assertEqual(len(masks), 2 ** (48 - len(basis) - 1))
        words = [0]
        for row in rows:
            words += [x ^ row for x in words]
        for m in masks:
            self.assertEqual(m.bit_count() % 2, 1)
            self.assertTrue(all((m & b).bit_count() % 2 == 0 for b in basis.values()))
            covered = 0
            for w in words:
                if w & ~m == 0:
                    covered |= w
            self.assertNotEqual(covered, m)  # a retained coordinate is always zero

    def test_reject_distance_five(self):
        # Even parity on 5 bits has only the all-ones nonzero dual word.
        with self.assertRaisesRegex(ValueError, "No odd dual word"):
            shortened_distance([17, 18, 20, 24], 31)


if __name__ == "__main__":
    unittest.main()
