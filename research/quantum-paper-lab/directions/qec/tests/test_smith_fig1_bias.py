import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_fig1_bias as model


def reference_rate(m, p, r):
    qz, qx = model.probabilities(p, r)
    groups = {}
    for bits in itertools.product((0, 1), repeat=m):
        syndrome = tuple(bits[i] ^ bits[i + 1] for i in range(m - 1))
        rec = min(
            (
                b
                for b in itertools.product((0, 1), repeat=m)
                if tuple(b[i] ^ b[i + 1] for i in range(m - 1)) == syndrome
            ),
            key=sum,
        )
        logical = int(all(a ^ b for a, b in zip(bits, rec)))
        w = sum(bits)
        groups.setdefault(syndrome, [0.0, 0.0])[logical] += qx**w * (1 - qx) ** (m - w)
    hx = math.fsum(sum(g) * model.rates.h2(g[1] / sum(g)) for g in groups.values())
    z = (1 - (1 - 2 * qz) ** m) / 2
    return (1 - hx - model.rates.h2(z)) / m


class Fig1BiasTests(unittest.TestCase):
    def test_rate_bounds(self):
        for p in (0.2945, 0.2955):
            for reverse in (False, True):
                low, high = model.rate_bounds(p, 8.9954, 9.0077, reverse)
                for r in (8.9954, 9, 9.0077):
                    value = max(
                        model.repetition_rate_r(m, p, r, reverse) for m in range(1, 34)
                    )
                    self.assertLessEqual(low, value)
                    self.assertLessEqual(value, high)
                lower, upper = map(
                    int, model.exact_envelope(p, 8.9954, 9.0077, reverse)
                )
                self.assertLessEqual(lower, upper)
                if reverse or p > 0.295:
                    self.assertLess(upper, 0)
                else:
                    self.assertGreater(lower, 0)
                if reverse:
                    self.assertLess(abs(high), 1e-12)
                else:
                    self.assertAlmostEqual(upper / model.cert.SCALE, high, places=9)

    def test_small_exact_rates(self):
        for m in range(1, 7):
            a, b = model.exact_rate(m, model.F(1, 4), model.F(1, 32))
            self.assertLessEqual(a, b)
            self.assertAlmostEqual(
                a / model.cert.SCALE, reference_rate(m, 35 / 128, 8), places=13
            )

    def test_independent_enumeration(self):
        for m in range(1, 7):
            self.assertAlmostEqual(
                model.repetition_rate_r(m, 0.23, 7),
                reference_rate(m, 0.23, 7),
                places=12,
            )

    def test_boundaries_symmetry_and_monotonic_inverse(self):
        self.assertEqual(model.probabilities(0, 9), (0, 0))
        q = model.probabilities(0.23, 9)
        self.assertAlmostEqual(sum(q) - math.prod(q), 0.23, places=14)
        self.assertAlmostEqual(
            model.hash_at(0.23, 9), model.hash_at(0.23, 1 / 9), places=12
        )
        self.assertLess(model.hash_at(0.26, 1), model.hash_at(0.26, 9))
        self.assertAlmostEqual(
            model.r_at_hash(0.26, model.hash_at(0.26, 9)), 9, places=8
        )
        for args in ((1, 2), (0.2, 0.9)):
            with self.assertRaises(ValueError):
                model.probabilities(*args)

    def test_hash_only_common_interval_and_paper_threshold(self):
        result = model.calculate()
        inv, pred = result["hash_only_inversion"], result["prediction"]
        self.assertGreater(inv["common_r_interval"][0], 1)
        self.assertLessEqual(*inv["common_r_interval"])
        self.assertLess(abs(pred["best_threshold"] - 0.295), 0.0005)
        self.assertLess(pred["hashing_threshold"], 0.274)
        self.assertAlmostEqual(
            model.hash_at(pred["hashing_threshold"], inv["chosen_r_midpoint"]),
            0,
            places=12,
        )
        self.assertNotAlmostEqual(
            pred["hashing_threshold"], pred["r9_direct_hashing_threshold"], places=7
        )
        self.assertEqual(
            (pred["m_at_threshold"], pred["caption_m_at_threshold"]), (33, 1)
        )
        self.assertEqual(pred["whole_path_n"], 766)
        self.assertTrue(inv["common_r_interval"][0] < 9 < inv["common_r_interval"][1])
        for direction, name in ((False, "qx_over_qz_9"), (True, "qz_over_qx_9")):
            for m in (1, 4, 17, 33):
                self.assertAlmostEqual(
                    model.repetition_rate_r(m, 0.264, 9, direction),
                    model.rates.repetition_rate(m, 0.264, name),
                    places=13,
                )
        row = {"x": "2400", "hash_y": "1000", "best_y": "1100"}
        before = model.fit_bias([row])[-2:]
        row["best_y"] = "3000"
        self.assertEqual(before, model.fit_bias([row])[-2:])


if __name__ == "__main__":
    unittest.main()
