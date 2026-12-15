import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from qrm_supply import (
    max_fill,
    bipartite_fill,
    exhaustive,
    quadrants,
    rows_from_mask,
    wilson,
    paired,
)


class SupplyTest(unittest.TestCase):
    def test_exhaustive(self):
        result = exhaustive()
        self.assertEqual(result["greedy_bipartite_mismatches"], 0)
        self.assertEqual(result["reachable_upper_bound_violations"], 0)
        self.assertEqual(result["serial_reachable"], 64685)

    def test_archive(self):
        p = paired()
        self.assertEqual((p["all_match"], p["fixed_full"]), (100, 0))
        self.assertEqual((p["matched_sites"], p["gap"]), (90000, 1167))
        self.assertEqual(p["missing_by_round"][-1], p["gap"])

    def test_other_targets(self):
        for n in (1, 2, 3):
            for s in range(1 << (n * n)):
                rows = rows_from_mask(s, n)
                for t in range(n + 1):
                    self.assertEqual(max_fill(rows, t), bipartite_fill(rows, t))

    def test_geometry(self):
        self.assertEqual(max_fill([[0] * 4 for _ in range(4)], 2), 0)
        self.assertEqual(max_fill([[1] * 4 for _ in range(4)], 2), 4)
        rows = [[0] * 4 for _ in range(4)]
        rows[3] = [1] * 4
        self.assertEqual(max_fill(rows, 2), 2)

    def test_reflections(self):
        board = [[0] * 4 for _ in range(4)]
        for r, c in ((1, 1), (1, 2), (2, 1), (2, 2)):
            board[r][c] = 1
        for q in quadrants(board):
            self.assertEqual(q, [[0, 0], [0, 1]])

    def test_validation(self):
        for rows, t in (
            ([], 0),
            ([[1, 0]], 1),
            ([[2]], 1),
            ([[1]], -1),
            ([[1]], 2),
            ([[1]], 0.5),
        ):
            with self.assertRaises(ValueError):
                max_fill(rows, t)

    def test_interval(self):
        self.assertAlmostEqual(wilson(0, 10000)[1], 0.000384, places=6)
        self.assertAlmostEqual(wilson(10000, 10000)[0], 0.999616, places=6)


if __name__ == "__main__":
    unittest.main()
