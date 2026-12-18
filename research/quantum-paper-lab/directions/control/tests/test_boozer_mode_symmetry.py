import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boozer_mode_symmetry as model


class ModeSymmetry(unittest.TestCase):
    def test_channels(self):
        h, jumps, cross = model.operators(1)
        self.assertEqual((len(model.BASIS), len(jumps), len(cross)), (288, 14, 128))
        for (i, j), v in h.items():
            self.assertEqual(h[j, i], v.conjugate())
        decay = Counter()
        for op in jumps.values():
            self.assertEqual(len({i for i, j in op}), len(op))
            for (_, j), v in op.items():
                decay[j] += abs(v) ** 2
        for j in model.BASIS:
            s, _, _, a, b = j
            self.assertAlmostEqual(
                decay[j], 2 * ((s == "e") + model.K * (a + b)), places=12
            )

    def test_maps(self):
        for x in (0, 0.17, 1):
            for kind in "KYZ":
                errors = model.residuals(x, kind)
                self.assertEqual(len(errors), 16)
                if kind == "Z":
                    self.assertGreater(errors.pop("H"), 1)
                self.assertLessEqual(max(errors.values()), model.EPS)

    def test_short_time(self):
        self.assertAlmostEqual(model.fourth(), -300 / 91, places=12)
        self.assertEqual(model.fourth(0, 1), 0)
        self.assertEqual(model.fourth(1, 0), 0)

    def test_steady_moments_and_eigenvalue_bound(self):
        import json

        data = json.loads(model.ARCHIVE.read_text())
        rows = model.comparison()
        model.attach(rows, data)
        self.assertEqual(sum(row["any_analyzer"] for row in rows), 2)
        for row in rows:
            self.assertLessEqual(row["eigen_min"], row["plus"] + 1e-12)
            self.assertLessEqual(row["plus"], row["eigen_max"] + 1e-12)
            self.assertAlmostEqual(
                row["eigen_min"] * row["eigen_max"],
                row["na"] * row["nb"] - row["real"] ** 2 - row["imag"] ** 2,
                places=11,
            )
            if row["x"]:
                self.assertGreater(row["eigen_min"] - row["paper"], model.BAND)
        with self.assertRaises(ValueError):
            model.attach(rows, data[::-1])
        for got, expected in zip(
            model.steady_cross(data[1][1]), data[1][2:], strict=True
        ):
            self.assertAlmostEqual(got, expected, places=9)

    def test_overlap(self):
        rows = model.comparison()
        self.assertEqual(Counter(r["panel"] for r in rows), {"12c": 51, "12d": 48})
        self.assertEqual(Counter(r["required_sign"] for r in rows), {-1: 97, 0: 2})
        for r in rows:
            self.assertEqual(r["passed"], r["x"] == 0)
            if not r["passed"]:
                self.assertAlmostEqual(
                    r["mean"] - r["min_abs_real"], r["paper"] + model.BAND
                )
        self.assertAlmostEqual(max(r["min_normalized"] for r in rows), 0.8042778198)
