from fractions import Fraction as F
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_grid_conflict as s


class Certificate(unittest.TestCase):
    def test_strict_and_rounding(self):
        self.assertEqual(s.next_point(-10, 5, 0), -5)
        self.assertEqual(s.check_grid({1: (0, -51), 2: (0, 49)}, (100, 0)), [1])

    def test_no_step_count_left(self):
        d = s.read()
        z = s.prove(d)
        self.assertEqual(z["smallest_conflict"], [4, 5, 6, 9, 10, 11, 14])
        self.assertEqual(z["verified_six_row_subsets"], 3003)
        self.assertEqual(set(z["certificate"]["eliminated_by_row"]), set(range(1, 33)))
        self.assertEqual(len(s.check_grid(d, s.GRIDS[0])), 13)
        self.assertNotIn(5, s.check_grid(d, s.GRIDS[0]))
        self.assertEqual(sum(p - 50 <= r < p + 50 for p, r in d.values()), 9)

    def test_independent_witness_check(self):
        # Derive the first point with integer comparisons, without floor division.
        data = s.read()
        for u, v in s.GRIDS:
            points = [F(v + j * u, 10) for j in range(-40, 55)]
            matches = []
            for k, (p, r) in data.items():
                if all(
                    p - 50 <= next(x for x in points if x > r + e) < p + 50
                    for e in (-s.EPS, s.EPS)
                ):
                    matches.append(k)
            self.assertEqual(matches, s.check_grid(data, (u, v)))

    def test_invalidation_when_anchor_moves(self):
        data = s.read()
        data[5] = (data[5][0], F(-360))
        with self.assertRaises(ValueError):
            s.exclude(data)
