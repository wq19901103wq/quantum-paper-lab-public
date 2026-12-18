import json
import math
from pathlib import Path
import statistics
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_depol_paired as paired


class PairedThreshold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.center = paired.configured()
        cls.wings = json.loads((paired.HERE / "wings.json").read_text())
        cls.rows = [
            r
            for group in zip(cls.wings[::2], cls.center, cls.wings[1::2], strict=True)
            for r in group
        ]
        cls.result = paired.estimate(cls.d, cls.rows)

    def test_sources(self):
        self.assertEqual(len(self.wings), 36864)
        old = paired.prior.configured()
        self.assertEqual(old.STEP, 0.0002)
        self.assertEqual(self.d.STEP, 0.0001)
        for k in range(3):
            self.assertEqual(self.d.table(k) == old.table(k), k == 1)
            self.assertEqual(
                [r[0] for r in self.rows[k::3]],
                list(range(5610241318000, 5610241318000 + 18432)),
            )
        self.assertEqual(self.d.draw(None, 1, 7), self.center[7])

    def test_bad_pair_or_checkpoint(self):
        for row in (self.rows[2], self.rows[3], [*self.rows[0][:3], -1, 0]):
            with self.assertRaises(ValueError):
                self.d.validate(row, 0, 0)
        with self.assertRaises(ValueError):
            self.d.stats(self.rows[:-3])
        with self.assertRaises(ValueError):
            self.d.validate([*self.center[7][:3], 0, 0], 1, 7)

    def test_paired_deletion(self):
        h = 0.0001
        val = [[r[3] / r[2] for r in self.rows[k::3]] for k in range(3)]
        n = len(val[0])
        totals = list(map(math.fsum, val))

        def roots(a, b, c, target):
            self.assertTrue(a < b < c and a <= target <= c)
            main = (
                h * ((target - a) / (b - a) - 1)
                if b >= target
                else h * (target - b) / (c - b)
            )
            return main, h * (2 * (target - a) / (c - a) - 1)

        main, alt = roots(*totals, n)
        leave = [
            roots(*(s - x for s, x in zip(totals, group)), n - 1)
            for group in zip(*val, strict=True)
        ]
        se = statistics.stdev(x for x, _ in leave) * (n - 1) / math.sqrt(n)
        sd = statistics.stdev(x - y for x, y in leave) * (n - 1) / math.sqrt(n)
        r = self.result
        for key, expected in (
            ("delta_pp", main),
            ("outer_pct", 6.376753 + alt),
            ("se_pp", se),
            ("signed_shift_pp", main - alt),
            ("sensitivity_pp", abs(main - alt)),
            ("shift_se_pp", sd),
        ):
            self.assertAlmostEqual(r[key], expected, places=13)
        self.assertEqual(
            r["threshold_passed"],
            se <= 6e-6
            and abs(main - alt) <= 6e-6
            and abs(main) <= 3 * math.hypot(se, 6e-6),
        )
        self.assertAlmostEqual(
            r["delta_F"], 1 - 0.03 * (6.376753 + main) - 0.80869740, places=14
        )
        self.assertEqual(
            r["F_compatible"], abs(r["delta_F"]) <= 3 * math.hypot(0.03 * se, 1.8e-7)
        )

    def test_one_pair_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / "sample"
            self.d.build(exe)
            for k in (0, 2):
                row = self.d.draw(exe, k, 23)
                self.d.validate(row, k, 23)
                if sys.platform == "darwin":
                    for a, b in zip(row[3:], self.rows[3 * 23 + k][3:]):
                        self.assertAlmostEqual(a, b, places=6)
