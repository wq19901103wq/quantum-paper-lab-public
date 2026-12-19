"""Check the reverse count against forward Bell-label evolution."""

from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_first_hit as model


def forward(gate, rows):
    out = []
    for x in rows:
        if gate < 20:
            i, j = divmod(gate, 4)
            j += j >= i
            x ^= ((x >> (2 * j)) & 1) << (2 * i)
            x ^= ((x >> (2 * i + 1)) & 1) << (2 * j + 1)
        else:
            i = 2 * (gate % 5)
            if gate < 25:
                x ^= (((x >> i) ^ (x >> (i + 1))) & 1) * 3 << i
            elif gate < 30:
                x ^= ((x >> i) & 1) << (i + 1)
            else:
                x ^= 1 << i  # any fixed translation suffices
        out.append(x)
    return out


def ok(rows):
    seen = {}
    return all(seen.setdefault(x & 0x2A8, x & 3) == x & 3 for x in rows)


class Check(unittest.TestCase):
    def test_prefix(self):
        # First eight gates of the 9/6 solution in BDSW_FIVE_COMPARISON.
        prefix = [2, 5, 8, 13, 3, 12, 23, 27]
        start = [0] + [v << (2 * i) for v in (1, 2, 3) for i in range(5)]
        for g in prefix:
            start = forward(g, start)
            self.assertFalse(ok(start))
        self.assertTrue(ok(forward(26, start)))
        end, first = Counter(), Counter()

        def walk(rows, t, b, weight, earlier):
            if t == 3:
                return
            for g in range(31):
                new = forward(g, rows)
                hit = ok(new)
                w = weight * (1 if g < 20 else 4 if g < 30 else 20)
                k = (t + 1, b + (g < 20))
                if hit:
                    end[k] += w
                    if not earlier:
                        first[k] += w
                walk(new, *k, w, earlier or hit)

        walk(start, 0, 0, 1, False)
        _, rows = model.enumerate_paths(prefix)
        self.assertEqual(
            {(t, b): (e, f) for t, b, e, f in rows},
            {k: (v, first[k]) for k, v in end.items()},
        )
        self.assertNotEqual(end, first)

    def test_selection(self):
        for n in range(1, 6):
            # One target, one better solution and two worse per four slots.
            paths = list(product(range(4), repeat=n))
            p = model.selection(n, Fraction(1, 4), Fraction(1, 4))
            self.assertAlmostEqual(
                p["selected"], sum(min(s) == 1 for s in paths) / 4**n
            )
            self.assertAlmostEqual(p["appears"], sum(1 in s for s in paths) / 4**n)
            self.assertAlmostEqual(p["misses"], 1 - p["appears"])

    def test_distribution(self):
        header, rows = model.enumerate_paths()
        data, _ = model.summarize(header, rows)
        short, long = data["batches"]
        self.assertEqual([short["observed"], long["observed"]], [0, 60])
        self.assertEqual(short["winners"], [[14, 6]] * 2)
        self.assertEqual(long["winners"], [[9, 6]] * 2)
        self.assertEqual(
            Fraction(data["target_probability"]), Fraction(21493052473344, 80**11)
        )
        # 10/7 outranks 11/6 only under the operations-first ordering.
        self.assertEqual(
            Fraction(data["better_steps_first"]) - Fraction(data["better_bxor_first"]),
            Fraction(30041127936, 80**10),
        )
        for batch in (short, long):
            self.assertGreater(batch["selected_bxor_first"], batch["selected"])
        self.assertLess(long["selected"], short["selected"])
        self.assertGreater(long["appears"], short["appears"])
