from fractions import Fraction
import math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_collisions as c
import bdsw_parity as b


class Collisions(unittest.TestCase):
    def test_linear_for_each_mask(self):
        for m in (2, 3):
            for s in range(4**m):
                mask = b.bits_of(s, m)
                table = [c.step(c.labels(x, m), mask) for x in range(4**m)]
                for x, (p, a) in enumerate(table):
                    for y, (q, d) in enumerate(table):
                        self.assertEqual((p ^ q, a ^ d), table[x ^ y])

    def test_two_round_direct_pairs(self):
        rows = c.simulate(3)
        for full in (False, True):
            starts = 0 if full else 1

            def run(x, s, t):
                p, a = c.step(c.labels(x, 3), b.bits_of(s, 3))
                q, r = c.step(c.labels(a, 2), b.bits_of(t, 2))
                return (p, q), r

            counts = []
            for d in range(1, 64):
                x, y = 37, 37 ^ d
                survived = 0
                for s in range(starts, 64):
                    for t in range(starts, 16):
                        a, r = run(x, s, t)
                        bbits, u = run(y, s, t)
                        survived += a == bbits and r != u
                counts.append(Fraction(survived, (64 - starts) * (16 - starts)))
            row = next(
                r
                for r in rows
                if r["r"] == 2 and r["rule"].startswith("discard") == full
            )
            self.assertEqual(
                [str(min(counts)), str(max(counts))],
                [row["min_probability"], row["max_probability"]],
            )
            self.assertEqual(max(counts) <= Fraction(1, 4), True)
            self.assertEqual(len(set(counts)) > 1, full)

    def test_physical_branches(self):
        for x in (0, 27, 108, 177, 198, 255):
            pairs = c.labels(x, 4)
            for s in list(range(1, 16)) + [27, 64, 110, 147, 255]:
                mask = b.bits_of(s, 4)
                bit, remaining = c.step(pairs, mask)
                ref = b.product_state(c.labels(remaining, 3))
                for z, data in b.run_hash_circuit(pairs, mask).items():
                    allowed = int(z[0]) ^ int(z[1]) == bit
                    prob = data["probability"]
                    self.assertAlmostEqual(prob, 0.5 if allowed else 0, delta=1e-12)
                    if allowed:
                        projected = [math.sqrt(prob) * a for a in data["state"]]
                        amp = sum(a.conjugate() * v for a, v in zip(ref, projected))
                        self.assertAlmostEqual(abs(amp) ** 2, 0.5, delta=1e-12)
                        self.assertLess(
                            max(abs(v - amp * a) for a, v in zip(ref, projected)), 1e-12
                        )

    def test_nonempty_product_and_empty_convention(self):
        for row in c.simulate(4):
            n, r = row["n"], row["r"]
            self.assertEqual(row["exceeding_differences"], 0)
            if row["rule"] == "redraw_empty":
                expected = math.prod(
                    Fraction(4**m // 2 - 2, 4**m - 1) for m in range(n, n - r, -1)
                )
                self.assertEqual(Fraction(row["min_probability"]), expected)
                self.assertEqual(Fraction(row["max_probability"]), expected)
            else:
                self.assertEqual(row["parity_only_first_round"], "1/2")
        self.assertEqual(c.step(c.labels(48, 3), (0, 0, 0)), (0, 0))
