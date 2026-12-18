import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cat_block_axes as model
from test_cat_axes import physical_rate


class BlockAxesTest(unittest.TestCase):
    def test_physical(self):
        # Includes moving the reference block and local X/Y exchanges.
        f = 0.81112
        for axes in itertools.product(model.AXES, repeat=3):
            k = sum(a.endswith("Z") for a in axes)
            ref = physical_rate(2, 3, f, axes)
            self.assertAlmostEqual(model.rate(2, axes, f), ref, places=12)
            rep = ["XYZ"] * k + ["ZYX"] * (3 - k)
            self.assertAlmostEqual(model.rate(2, rep, f), ref, places=12)

    def test_local_symmetry(self):
        for n in (3, 5):
            for _, p in model.cat_flags(n, 0.81112):
                for axis in model.AXES:
                    rep = "XYZ" if axis.endswith("Z") else "ZYX"
                    self.assertEqual(
                        model.canonical(*model.permute(p, axis)),
                        model.canonical(*model.permute(p, rep)),
                    )

    def test_flags(self):
        axes = ["XZY", "XYZ", "YXZ", "ZXY", "YZX"]
        for f in (0.25, 0.81, 1):
            flags = model.flags(5, axes, f)
            self.assertEqual(sum(w for w, _ in flags), 2**24)
            self.assertAlmostEqual(sum(w * sum(p) for w, p in flags), 1)
        for f, info in ((0.25, -1), (1, 1)):
            self.assertAlmostEqual(model.rate(5, axes, f) * 25, info)
        with self.assertRaises(ArithmeticError):
            model.bracket(lambda f: 1)

    def test_exact(self):
        f = model.Fraction(81112, 100000)
        for axes in (["XYZ"] * 3, ["ZYX", "YZX", "YXZ"]):
            lo, hi = model.exact_rate_bounds(2, axes, f)
            self.assertLessEqual(lo, hi)
            self.assertAlmostEqual(
                lo / model.cert.SCALE, physical_rate(2, 3, float(f), axes), places=12
            )
        for f, expected in ((model.Fraction(1, 4), -1), (model.Fraction(1), 1)):
            lo, hi = model.exact_rate_bounds(2, ["XYZ"] * 3, f)
            self.assertLessEqual(lo * 6, expected * model.cert.SCALE)
            self.assertGreaterEqual(hi * 6, expected * model.cert.SCALE)

    def test_targets(self):
        rows = list(model.compare())
        self.assertEqual(len(rows), 16)
        for name, m, best in [("cat_3x5", 5, 5), ("cat_5x3", 3, 0), ("cat_5x5", 5, 0)]:
            group = [r for r in rows if r["method"] == name]
            self.assertEqual(sum(r["sequences"] for r in group), 6**m)
            self.assertEqual([r["fixed_z"] for r in group if r["closest"]], [best])
            self.assertEqual(
                [r["fixed_z"] for r in group if r["passed"]], [] if best else [0]
            )
            for r in group:
                self.assertEqual(r["window"], "crossing" if r["passed"] else "excluded")
                self.assertLess(r["rate_lo"], 0)
                self.assertGreater(r["rate_hi"], 0)
                self.assertEqual(r["hi"] - r["lo"], 2**-38)
