import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cat_syndromes as cs
from cat_capacity import two_rate


def brute(n, m, f, mode, frame):
    """Physical Pauli enumeration, independent of channel/compression formulas."""
    joint = {}
    for errors in itertools.product(range(4), repeat=n * m):
        probability = math.prod(f if e == 0 else (1 - f) / 3 for e in errors)
        xs, zs, weights, full = [], [], [], []
        for b in range(m):
            block = errors[b * n : (b + 1) * n]
            x = [e >> 1 for e in block]
            z = [e & 1 for e in block]
            syndrome = tuple(v ^ x[0] for v in x[1:])
            w = sum(syndrome)
            lx = x[0] ^ int(frame == "minimum" and 2 * w > n)
            # Original H, followed by outer repetition decoder.
            xs.append(sum(z) % 2)
            zs.append(lx)
            weights.append(w)
            full.append(syndrome)
        outer = tuple(v ^ xs[0] for v in xs[1:])
        if mode == "full":
            inner = tuple(full)
        elif mode == "weight":
            inner = tuple(weights)
        elif mode == "folded":
            inner = tuple(min(w, n - w) for w in weights)
        elif mode == "binary":
            inner = tuple(int(w != 0) for w in weights)
        elif mode == "total":
            inner = sum(weights)
        else:
            inner = ()
        key = (outer, inner)
        v = joint.setdefault(key, [0.0] * 4)
        v[2 * xs[0] + sum(zs) % 2] += probability
    mass = math.fsum(sum(p) for p in joint.values())
    if abs(mass - 1) > 2e-13:
        raise AssertionError(mass)
    h = 0.0
    for p in joint.values():
        s = sum(p)
        h -= sum(x * math.log2(x / s) for x in p if x > 0)
    return (1 - h) / (n * m)


class Syndromes(unittest.TestCase):
    def test_physical_enumeration(self):
        for n, m in ((2, 2), (3, 2)):
            for f in (0.25, 0.81112, 1.0):
                for frame in ("none", "minimum"):
                    for mode in cs.MODES:
                        with self.subTest(n=n, m=m, f=f, frame=frame, mode=mode):
                            self.assertAlmostEqual(
                                cs.rate(n, m, f, mode, frame),
                                brute(n, m, f, mode, frame),
                                places=12,
                            )

    def test_full_and_data_processing(self):
        for n, m in cs.CODES:
            for f in (0.75, 0.80944, 0.81112, 0.93, 1.0):
                for frame in ("none", "minimum"):
                    r = {mode: cs.rate(n, m, f, mode, frame) for mode in cs.MODES}
                    self.assertAlmostEqual(r["full"], two_rate(n, m, f), places=13)
                    self.assertAlmostEqual(r["full"], r["weight"], places=13)
                    for mode in ("folded", "binary", "total"):
                        self.assertGreaterEqual(r["weight"] + 1e-13, r[mode])
                        self.assertGreaterEqual(r[mode] + 1e-13, r["discard"])

    def test_partition_scan(self):
        scan = cs.partition_scan()
        for frame in ("none", "minimum"):
            self.assertEqual(scan[frame]["3"]["compatible"], [])
            delta = 15 * 5e-6
            bound = (
                2 * delta
                - delta * math.log2(delta)
                - (1 - delta) * math.log2(1 - delta)
            )
            self.assertLess(bound, 0.00129)
            gap = min(
                abs(15 * r[0]) for r in scan[frame]["3"]["rates_at_paper"].values()
            )
            self.assertGreater(gap, bound)
            for n in (3, 5):
                self.assertEqual(
                    len(scan[frame][str(n)]["rates_at_paper"]),
                    scan[frame][str(n)]["count"],
                )
        self.assertEqual(scan["none"]["5"]["compatible"], ["01234"])
        self.assertEqual(
            scan["minimum"]["5"]["compatible"], ["01221", "01223", "01231", "01234"]
        )

    def test_partitions_and_inputs(self):
        self.assertEqual(len(list(cs.partitions(3))), 5)
        self.assertEqual(len(list(cs.partitions(5))), 52)
        for labels in cs.partitions(3):
            self.assertEqual(labels[0], 0)
        with self.assertRaises(ValueError):
            cs.rate(3, 5, 0.8, frame="bad")
        with self.assertRaises(ValueError):
            cs.rate(3, 5, 0.8, mode="bad")
        for frame in ("none", "minimum"):
            self.assertAlmostEqual(
                cs.rate(3, 5, 0.81, frame=frame, labels=(0, 0, 0)),
                cs.rate(3, 5, 0.81, "discard", frame),
                places=14,
            )


if __name__ == "__main__":
    unittest.main()
