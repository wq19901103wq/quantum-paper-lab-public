import itertools
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_five_two as f
import fern_adaptive as fa


class FernFiveTwoTest(unittest.TestCase):
    def test_exact_integer_mass_and_level_one_direct(self):
        pn = f.SCALE // 10
        post, rows, total, counts = f.classes(pn)
        self.assertEqual(len(counts), 4)
        self.assertEqual(sorted(counts.values()), [1, 5, 5, 5])
        self.assertEqual(total, f.SCALE**5)
        # Independent Pauli weights and symplectic checks, no state increments.
        joint = [[0] * 4 for _ in range(16)]
        for e in itertools.product("IXZ", repeat=5):
            checks = ("XZZXI", "IXZZX", "XIXZZ", "ZXIXZ")
            index = sum(
                (sum(a != "I" and b != "I" and a != b for a, b in zip(e, g)) % 2) << k
                for k, g in enumerate(checks)
            )
            logical = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}[
                e.count("X") % 2, e.count("Z") % 2
            ]
            joint[index][logical] += (f.SCALE - 2 * pn) ** e.count("I") * pn ** (
                5 - e.count("I")
            )
        self.assertEqual(joint, rows)
        direct = math.fsum(
            sum(r) / total * fa.shannon([x / sum(r) for x in r]) for r in rows if sum(r)
        )
        self.assertAlmostEqual(f.eval_entropy(pn, 1), direct, places=13)
        self.assertAlmostEqual(sum(m for m, _ in post), 1.0, places=13)

    def test_small_level_two_mass(self):
        pn = f.SCALE // 10
        post, _, _, _ = f.classes(pn)
        self.assertEqual(len(post), 4)
        self.assertEqual(len(f.cyclic_orbits()), 208)
        self.assertEqual(sum(n for _, n in f.cyclic_orbits()), 1024)
        direct = math.fsum(
            math.prod(post[i][0] for i in item)
            * fa.outer_orbit_entropy("five", post, item)
            for item in itertools.product(range(4), repeat=5)
        )
        self.assertAlmostEqual(f.eval_entropy(pn, 2), direct, places=13)

    def test_all_thresholds(self):
        for level in range(3):
            n, p, h = f.root(level)
            self.assertLess(abs(h - 1), 1e-10)
            self.assertLess(f.eval_entropy(n - 4096, level), 1)
            self.assertGreater(f.eval_entropy(n + 4096, level), 1)


if __name__ == "__main__":
    unittest.main()
