import importlib.util
import sys
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "fern_shor_channel.py"
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("fern_shor_channel", SCRIPT)
fg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fg)


class PauliRecursionTests(unittest.TestCase):
    def test_channel_conversion_and_normalization(self):
        for c in ((1, 0, 0, 0), (0.7, 0.1, 0.1, 0.1)):
            self.assertAlmostEqual(sum(fg.from_bloch(fg.bloch(c))), 1)
            for p in fg.from_bloch(fg.bloch(c)):
                self.assertGreaterEqual(p, -1e-14)

    def test_pauli_multiplication(self):
        self.assertEqual(fg.multiply((1, 0), (0, 1)), (1, 1))
        self.assertEqual(fg.multiply((1, 1), (1, 1)), (0, 0))

    def test_channel_enumeration_retains_joint_y(self):
        out = fg.majority_block((0.7, 0.1, 0.1, 0.1), 3, "bf")
        self.assertAlmostEqual(sum(out), 1, places=13)
        self.assertGreater(out[2], 0)
        self.assertAlmostEqual(out[2], out[1], places=14)

    def test_joint(self):
        import itertools

        p = (0.78, 0.04, 0.06, 0.12)
        # Count triple patterns directly in a 9-site block, not via two channels.
        expected = [0.0] * 4
        for word in itertools.product(range(4), repeat=9):
            xs = [sum(i in (1, 2) for i in word[j : j + 3]) >= 2 for j in (0, 3, 6)]
            zs = [sum(i in (2, 3) for i in word[j : j + 3]) % 2 for j in (0, 3, 6)]
            idx = fg.PAULI.index((sum(xs) % 2, int(sum(zs) >= 2)))
            expected[idx] += fg.math.prod(p[j] for j in word)
        out = fg.recursion(p, 3, 3)
        for x, y in zip(out, expected):
            self.assertLess(abs(x - y), 2e-12)
        self.assertGreater(
            abs(fg.bloch(out)[1] - fg.bloch(out)[0] * fg.bloch(out)[2]), 1e-5
        )

    def test_identity_and_composition(self):
        ident = (1.0, 0.0, 0.0, 0.0)
        self.assertEqual(fg.compose(ident, (0.7, 0.1, 0.1, 0.1)), (0.7, 0.1, 0.1, 0.1))
        self.assertEqual(fg.majority_block(ident, 3, "pf"), ident)

    def test_scalar_axis_identity(self):
        for t in (0, 0.13, 0.5, 0.91, 1):
            self.assertAlmostEqual(fg.scalar_f(3, t), (3 * t - t**3) / 2, places=13)
            self.assertAlmostEqual(
                fg.scalar_f(5, t), (15 * t - 10 * t**3 + 3 * t**5) / 8, places=13
            )

    def test_nine_bit_rahn_axes(self):
        import sys

        sys.path.insert(0, str(SCRIPT.parent))
        import rahn

        for t in (0.31, 0.7, 0.92):
            c = fg.from_bloch((t, t, t))
            out = fg.recursion(c, 3, 3, "printed_nine")
            v = fg.bloch(out)
            self.assertAlmostEqual(v[0], rahn.shor_r(t), places=12)
            self.assertAlmostEqual(v[2], rahn.shor_p(t), places=12)

    def test_results_have_full_pauli_sides(self):
        d = fg.calculate()
        self.assertEqual(len(d["maps"]), 4)
        self.assertEqual(
            [r["passed"] for r in d["comparisons"]], [True, False, False, True]
        )
        for name, row in d["maps"].items():
            self.assertAlmostEqual(row["sides"]["below"]["final_probabilities"]["I"], 1)
            self.assertAlmostEqual(
                row["sides"]["above"]["final_probabilities"]["I"], 0.5
            )
            for delta in d["probabilities"][name][
                "independent_xz_mapping_difference"
            ].values():
                self.assertLess(abs(delta), 2e-12)
        for row in d["maps"].values():
            for side in row["sides"].values():
                self.assertEqual(set(side["final_probabilities"]), set(fg.NAMES))
                self.assertAlmostEqual(side["normalization"], 1, places=11)


if __name__ == "__main__":
    unittest.main()
