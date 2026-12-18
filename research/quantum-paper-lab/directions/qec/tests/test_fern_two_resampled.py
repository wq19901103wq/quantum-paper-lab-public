import json, math, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_two_resampled as t


class TwoPauli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pilot = json.loads((t.HERE / "pilot_batches.json").read_text())
        cls.expanded = json.loads((t.HERE / "expanded_batches.json").read_text())

    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "sample"
            for r, rows in [(1, self.pilot), (t.REPS, self.expanded)]:
                t.build(exe, r)
                row = t.draw(exe, 1, 0, reps=r)
                t.validate(row, 1, 0, r)
                if sys.platform == "darwin":
                    for x, y in zip(row[3:], rows[1][3:]):
                        self.assertAlmostEqual(x, y, places=6)
                if r == 1:
                    leaf = t.draw(exe, 1, 0, depth=0)
                    self.assertEqual(leaf[2], 1)
                    self.assertAlmostEqual(leaf[3] ** 2, leaf[4])
                    self.assertTrue(0 <= leaf[3] <= 2)

    def test_law(self):
        self.assertEqual(t.law(1)[0], t.pools.old.table(2, 1))
        self.assertIn(b"out[0]=leaf<12>();", t.source())
        for k in range(3):
            self.assertNotEqual(t.law(k)[1], t.law(k, t.REPS)[1])
        self.assertAlmostEqual(t.root((0.8, 0.9, 1.1)), t.STEP / 2)
        self.assertAlmostEqual(t.root((0.9, 1.1, 1.2)), -t.STEP / 2)
        with self.assertRaises(ValueError):
            t.root((0.9, 0.8, 1.1))

    def test_batches(self):
        with self.assertRaises(ValueError):
            t.stats(self.pilot[:-1], 1)
        with self.assertRaises(ValueError):
            t.validate(self.pilot[0], 0, 0, t.REPS)
        with self.assertRaises(ValueError):
            t.validate(self.expanded[0], 1, 0, t.REPS)
        a, b = t.stats(self.pilot, 1), t.stats(self.expanded, t.REPS)
        self.assertFalse(a["threshold_passed"])
        self.assertTrue(b["threshold_passed"])
        self.assertAlmostEqual(b["se_pp"], 0.00004223698292, places=11)
        self.assertAlmostEqual(b["local_pct"], 11.40036280170, places=10)
        self.assertLess(abs(b["delta_pp"]), 3 * math.hypot(t.SE, b["se_pp"]))
        self.assertEqual(b["leaves_per_group"], 6250000)
