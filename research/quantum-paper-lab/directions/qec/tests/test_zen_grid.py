import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_grid as grid


class Grid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.rows = grid.replay()

    def test_archive(self):
        self.assertEqual(set(dict(grid.inputs())), {f"9_{i}.stim" for i in (0, 1, 2, 4, 5, 7, 8)})
        for name, _ in grid.inputs():
            v = self.s[name]
            self.assertEqual(v["flag_map"], {"10": 10, "12": 9, "14": 11, "16": 12})
            self.assertTrue(v["same_cx_multiset"] and v["same_tableau"])
            self.assertFalse(v["same_cx_order"])
            self.assertLess(v["max_delta_acceptance"], 2e-14)
        with self.assertRaises(ValueError):
            grid.compact("H 0 1\nCX 0 2")

    def test_reference_and_bounds(self):
        self.assertEqual(len(self.rows), 200)
        self.assertEqual(self.s["flag"]["points_passed"], 13)
        self.assertEqual(self.s["msmt"]["points_passed"], 20)
        for r in self.rows:
            self.assertEqual(r["within"], r["lower"] <= r["paper"] <= r["upper"])
        self.assertEqual({n for n, _ in grid.inputs() if self.s[n]["all_criteria"]},
                         {"9_0.stim", "9_5.stim"})

    def test_one_change(self):
        self.assertEqual(set(self.s["exchange"]["identical_counts"]), {"9_0.stim", "9_5.stim"})
        self.assertEqual(self.s["exchange"]["changed_fault_kernels"], 2)
        for name, expected in (("flag", Fraction(688, 225)), ("exchange", Fraction(112, 45)),
                               ("msmt", Fraction(592, 45))):
            counts = self.s[name]["counts"]
            self.assertEqual(counts["failed"][:2], [0, 0])
            self.assertEqual(Fraction(counts["failed"][2], counts["denominator"]), expected)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "new" / "metrics.json"
            subprocess.run([sys.executable, "-B", grid.__file__, "--exact-only", "--output", str(out)],
                           check=True)
            self.assertEqual(json.loads(out.read_text()), self.s)
            with (out.parent/"comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 200)
