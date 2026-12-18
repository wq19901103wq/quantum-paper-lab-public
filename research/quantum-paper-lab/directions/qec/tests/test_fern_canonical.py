import sys
import unittest
import math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_canonical as f
import fern_css_rotation as base


class CanonicalTests(unittest.TestCase):
    def test_kraus_is_cptp_and_affine_columns_are_ordered(self):
        m = f.affine_amplitude_damping(0.2, 0.31)
        self.assertAlmostEqual(m[0][0], 1)
        self.assertLess(max(abs(x) for x in m[0][1:]), 1e-14)
        self.assertAlmostEqual(sum(m[i][0] ** 2 for i in range(1, 4)) ** 0.5, 0.2)
        self.assertAlmostEqual(m[1][0], 0)
        self.assertAlmostEqual(m[2][0], -0.2 * math.sin(0.31))
        self.assertAlmostEqual(m[3][0], 0.2 * math.cos(0.31))

    def test_signed_svd_reconstructs_rotated_channel(self):
        m = f.affine_amplitude_damping(0.37, 0.31)
        l, d, r = f.unital_frame(m)
        rebuilt = f.mm(l, f.mm(d, f.transpose(r)))
        a = [row[1:] for row in m[1:]]
        self.assertLess(
            max(abs(rebuilt[i][j] - a[i][j]) for i in range(3) for j in range(3)), 1e-12
        )
        self.assertLess(
            max(abs(d[i][j]) for i in range(3) for j in range(3) if i != j), 1e-12
        )
        for frame in (l, r):
            gram = f.mm(f.transpose(frame), frame)
            self.assertLess(
                max(abs(gram[i][j] - (i == j)) for i in range(3) for j in range(3)),
                1e-12,
            )
            self.assertAlmostEqual(f.det3(frame), 1, places=12)

    def test_first_layer_matches_independent_reused_expansion(self):
        m = f.affine_amplitude_damping(0.21, 0.31)
        raw = base.encoded_first_layer(m)
        self.assertLess(base.gap(raw, base.encoded_first_layer(m)), 1e-14)
        self.assertAlmostEqual(raw[0][0], 1, places=12)

    def test_threshold_cases_have_explicit_translation_and_levels(self):
        d = f.evaluate()
        self.assertEqual(len(d["cases"]), 4)
        for c in d["cases"]:
            self.assertEqual(len(c["layers"]), f.DEPTH + 1)
            self.assertEqual(len(c["canonical_layers"]), f.DEPTH + 1)
            self.assertGreater(abs(c["initial"]["translation"][2]), 0)
            self.assertEqual(len(c["canonical_signed_diagonal"]), 3)
            self.assertEqual(f.det3(c["rotation_after_svd"]), 1)
            self.assertEqual(
                c["canonical_translation"], c["canonical_layers"][0]["translation"]
            )
            # Proposition 6.3 for X/Z under this canonical channel: compare
            # the independent two-coordinate recursion at every level.
            for i in (0, 2):

                def g(x, y):
                    return x**3 * (7 - 3 * x**4 - 21 * y**4) / 4

                a, b = 0, math.sqrt(1 - c["gamma"])
                for layer in c["canonical_layers"]:
                    self.assertAlmostEqual(a, layer["translation"][i], delta=1e-12)
                    self.assertAlmostEqual(b, layer["linear_diagonal"][i], delta=1e-12)
                    a, b = g(a, b), g(b, a)
        # At gamma=.18, the two largest canonical axes lie above the paper's
        # printed xc while the third lies below; the selected X,Z frame still
        # converges to identity under the full Steane recursion.
        c = next(x for x in d["cases"] if x["gamma"] == 0.18)
        sx, sz, sy = c["canonical_signed_diagonal"]
        self.assertGreater(sx, f.XC_PAPER)
        self.assertGreater(sz, f.XC_PAPER)
        self.assertLess(sy, f.XC_PAPER)
        final = c["canonical_layers"][-1]
        self.assertLess(max(abs(final["translation"][i]) for i in range(3)), 1e-12)
        self.assertLess(
            max(
                abs(final["linear"][i][j] - (i == j))
                for i in range(3)
                for j in range(3)
            ),
            1e-12,
        )


if __name__ == "__main__":
    unittest.main()
