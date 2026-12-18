import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import cat_outer_parity as module
from cat_capacity import conditional_information


class OuterParityTests(unittest.TestCase):
    def test_all_nonzero_vectors_have_expected_dimensions(self):
        self.assertEqual(
            [len(module.vectors(m - 1)) for _, m in module.CANDIDATES], [15, 3, 15]
        )
        self.assertEqual(len(set(module.vectors(4))), 15)

    def test_probability_merge_precedes_entropy(self):
        inner, outer, f, vector = 2, 3, 0.83, "10"
        bins = module._complete_bins(inner, outer, f, False)
        self.assertAlmostEqual(
            sum(m * sum(p) for group in bins for m, p in group), 1.0, places=13
        )
        raw_flags = [(m, p) for group in bins for m, p in group]
        merged_by_record = {}
        for syndrome, group in enumerate(bins):
            coset = module._coset_key(vector, syndrome)
            for index, (multiplicity, values) in enumerate(group):
                key = (coset, index, multiplicity)
                prev = merged_by_record.get(key, [multiplicity, [0.0] * 4])
                for k, value in enumerate(values):
                    prev[1][k] += value
                merged_by_record[key] = prev
        direct = conditional_information(list(merged_by_record.values())) / (
            inner * outer
        )
        self.assertAlmostEqual(
            module._rate(inner, outer, vector, False, f), direct, places=14
        )
        self.assertLessEqual(
            direct, conditional_information(raw_flags) / (inner * outer) + 1e-13
        )

    def test_grouped_matches_explicit_enumeration(self):
        from unittest.mock import patch

        full = module._complete_bins(3, 5, 0.82, False)
        for v in ("0011", "0101", "1111"):
            grouped = module._rate(3, 5, v, False, 0.82)
            with patch.object(module, "_complete_bins", return_value=full):
                self.assertAlmostEqual(
                    grouped, module._rate(3, 5, v, False, 0.82), places=13
                )

    def test_original_order_coordinate_symmetry_only(self):
        self.assertAlmostEqual(
            module._rate(2, 4, "100", False, 0.83),
            module._rate(2, 4, "001", False, 0.83),
            places=14,
        )
        self.assertNotAlmostEqual(
            module._rate(3, 4, "100", True, 0.83),
            module._rate(3, 4, "001", True, 0.83),
            places=10,
        )

    def test_old_last_bit_regression(self):
        expected = {
            (3, 5, False): 0.8207073588467964,
            (3, 5, True): 0.8111257078636456,
            (5, 3, False): 0.8232051022631808,
            (5, 3, True): 0.8121439529445453,
            (5, 5, False): 0.8170253516205364,
            (5, 5, True): 0.809769793066188,
        }
        for (inner, outer, sorted_order), value in expected.items():
            with self.subTest(inner=inner, outer=outer, sorted=sorted_order):
                got = module._root(
                    inner, outer, "0" * (outer - 2) + "1", sorted_order, 44
                )
                self.assertAlmostEqual(got, value, places=11)


if __name__ == "__main__":
    unittest.main()
