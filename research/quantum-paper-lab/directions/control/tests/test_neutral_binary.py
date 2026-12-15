"""Small independent checks; no duplicate production integration."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import neutral_binary as binary
import neutral_motion_grid as grid


class BinaryTests(unittest.TestCase):
    def test_elevation_and_weights(self):
        groups = {m: {j: (m+2*j)/20 for j in range(m+1)} for m in range(1, 6)}
        for n in grid.N_RANGE:
            b = binary.coefficients(groups, n)
            for u in (0., .17, .5, 1.):
                direct = sum(math.comb(n, m)/2**n * sum(
                    math.comb(m, j)*u**(m-j)*(1-u)**j*groups[m][j]
                    for j in range(m+1)) for m in range(1, n+1))
                self.assertAlmostEqual(binary.value(b, u), direct, places=14)

    def test_split(self):
        b = [.1, .7, .2, .8]
        left, right = binary.split(b)
        for v in (.1, .5, .9):
            # split indexes v=1-u
            self.assertAlmostEqual(binary.value(left, 1-v),
                                   binary.value(b, 1-v/2))
            self.assertAlmostEqual(binary.value(right, 1-v),
                                   binary.value(b, (1-v)/2))

    def test_global_outcomes(self):
        self.assertEqual(binary.search({2: [2, 2, 2]}, {2: 0}, .1)["status"], "excluded")
        self.assertEqual(binary.search({2: [0, 1, 0]}, {2: .5}, .01)["status"], "witness")
        self.assertEqual(binary.search({2: [0, 1, 0]}, {2: .4}, .001,
                                       max_depth=0)["status"], "unknown")
        # Individual feasible bands are disjoint: no common u.
        r = binary.search({2: [0, 1], 3: [1, 0]}, {2: .1, 3: .1}, .02)
        self.assertEqual(r["status"], "excluded")
        self.assertGreater(r["visits"], 1)

    def test_two_groups_vs_atomic(self):
        for a in (1., .5):
            phase, m, j, dt = .3, 3, 1, .05
            loss, balance = binary.group_run(a, dt, m, j, phase)
            phases = [phase]*(m-j)+[phase+math.pi]*j+[0.]*(5-m)
            full = grid.branch_system(a, dt, phases, 1 << m)[-1]
            self.assertAlmostEqual(loss, full[6], places=12)
            self.assertLess(abs(balance), 1e-6)
            opposite = binary.group_run(a, dt, m, m-j, phase+math.pi)[0]
            self.assertAlmostEqual(loss, opposite, places=12)
            equal = binary.group_run(a, dt, 2, 1, phase)[0]
            shifted = binary.group_run(a, dt, 2, 1, phase+math.pi)[0]
            self.assertAlmostEqual(equal, shifted, places=12)

    def test_invalid(self):
        for dt in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                binary.group_run(.5, dt, 2, 1, 0)


if __name__ == "__main__":
    unittest.main()
