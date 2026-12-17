import importlib.util
import csv
import json
import math
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "scripts/colmenarez_residues.py"
spec = importlib.util.spec_from_file_location("residues", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ResidueTests(unittest.TestCase):
    def test_count_range_boundaries(self):
        self.assertEqual(m.count_range(0.0, 10), (0, 0))
        self.assertEqual(m.count_range(0.25, 4), (1, 1))

    def test_exact_small_n_enumeration(self):
        for n in range(2, 12):
            q = 0.23
            for lo in range(n + 1):
                hi = min(n, lo + 2)
                vals = [
                    math.comb(n, k) * q**k * (1 - q) ** (n - k)
                    for k in range(lo, hi + 1)
                ]
                expected = [
                    sum(v for k, v in zip(range(lo, hi + 1), vals) if k % 4 == r)
                    / sum(vals)
                    for r in range(4)
                ]
                actual = m.mod4_conditional(q, n, lo, hi)
                for a, b in zip(actual, expected):
                    self.assertAlmostEqual(a, b, places=12)

    def test_all_archived_intervals(self):
        data = m.analyze()
        with m.INPUT.open(newline="") as stream:
            reference = list(csv.DictReader(stream))
        self.assertEqual(len(data), 362)
        for a, b in zip(data, reference):
            self.assertEqual(
                [a["count_lo"], a["count_hi"]],
                json.loads(b["author_40000000_possible_errors"]),
            )
            self.assertEqual(
                a["forced_multiple_of_4"], a["width"] == 1 and a["count_lo"] % 4 == 0
            )
            self.assertAlmostEqual(sum(a["conditional_mod4_probabilities"]), 1)
        self.assertEqual(sum(a["forced_multiple_of_4"] for a in data), 105)

    def test_invalid_bounds(self):
        with self.assertRaises(ValueError):
            m.mod4_conditional(0.25, 10, 4, 3)

    def test_wide_interval_has_all_residues(self):
        p = m.mod4_conditional(0.2, 100, 10, 70)
        self.assertAlmostEqual(sum(p), 1.0, places=12)
        self.assertTrue(all(x > 0 for x in p))


if __name__ == "__main__":
    unittest.main()
