import json, math, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_xz_depth as f


class DepthTests(unittest.TestCase):
    def test_leaf_masses_and_alias(self):
        for k in range(3):
            p = (f.CENTER + f.STEP * (k - 1)) / 100
            x, z = f.laws(p)
            self.assertEqual((len(x), len(z)), (3655, 85))
            # The expected X bias is the 84-fold product of the
            # majority decoder's mean sign for an inner block.
            err = sum(math.comb(5, i) * p**i * (1 - p) ** (5 - i) for i in range(3, 6))
            self.assertAlmostEqual(
                math.fsum(w * b for w, b in x), (1 - 2 * err) ** 84, delta=1e-13
            )
            for law, bits in [(x, 12), (z, 7)]:
                self.assertAlmostEqual(math.fsum(q for q, v in law), 1, delta=1e-13)
                scale = 1 << (64 - bits)
                actual = math.fsum(
                    (cut * a * a + (scale - cut) * b * b) / scale
                    for cut, a, b in f.alias(law, bits)
                ) / (1 << bits)
                self.assertAlmostEqual(
                    actual, math.fsum(q * v * v for q, v in law), delta=1e-13
                )

    def test_root_and_incomplete_groups(self):
        self.assertAlmostEqual(f.root([0.7, 0.9, 1.1]), f.STEP / 2)
        with self.assertRaises(ValueError):
            f.root([1.0, 0.9, 1.3])
        with self.assertRaises(ValueError):
            f.stats([])

    def test_replay_whole_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "sample"
            for fresh, name in [(False, "batches.json"), (True, "resampled.json")]:
                rows = json.loads((f.HERE / name).read_text())
                f.build(exe, fresh)
                result = f.draw(exe, 1, 0, fresh=fresh)
                self.assertEqual(result[:3], rows[1][:3])
                for a, b in zip(result[3:], rows[1][3:]):
                    self.assertAlmostEqual(a, b, delta=1e-7)
                f.stats(rows, fresh)
                with self.assertRaises(ValueError):
                    f.validate(result, 1, 1, fresh)
