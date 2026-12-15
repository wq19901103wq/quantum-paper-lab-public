"""Geometry and full-population regression checks; no external packages."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from cat_caps import inverse, overlaps


class CapsTests(unittest.TestCase):
    def test_inverse_horizontal_and_rotation(self):
        for pair in (((0., 0.), (10., 0.)), ((1., 2.), (7., 10.))):
            corrected, valid = inverse(pair)
            self.assertTrue(valid)
            self.assertAlmostEqual(math.dist(*corrected), 6.)
            for old, new in zip(pair, corrected):
                self.assertAlmostEqual(math.dist(old, new), 2.)
            self.assertEqual(tuple(map(sum, zip(*pair))),
                             tuple(map(sum, zip(*corrected))))

    def test_short_not_silently_collapsed(self):
        pair = ((0., 0.), (0., 3.))
        self.assertEqual(inverse(pair), (pair, False))
        self.assertEqual(inverse(((0., 0.), (4., 0.))),
                         (((2., 0.), (2., 0.)), True))

    def test_overlap_source_and_separated(self):
        a = ((1202., 1335.5), (1203., 1331.5))
        b = ((1203., 1337.5), (1205., 1333.5))
        self.assertTrue(overlaps(a, b))
        self.assertTrue(overlaps(b, a))
        self.assertFalse(overlaps(a, tuple((x+20, y) for x, y in b)))
        self.assertFalse(overlaps(((0., 0.), (2., 0.)), ((8., 0.), (10., 0.))))

    def test_cli_all_points_and_serialization(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp)/"metrics.json"
            subprocess.run([sys.executable, "-B",
                            str(Path(__file__).resolve().parents[1]/"scripts/cat_caps.py"),
                            "--output", str(output)], check=True)
            m = json.loads(output.read_text())
            with output.with_name("comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1259)
            self.assertEqual(m["overall"]["continuous"]["outside"], 245)
            self.assertEqual(m["overall"]["before"]["outside"], 11)
            self.assertEqual(m["overall"]["after"]["outside"], 1)
            self.assertEqual(m["old_failures"]["on_overlap"], 8)
            self.assertEqual(m["old_failures"]["repaired"], 10)
            self.assertEqual(m["newly_outside"], 0)
            self.assertEqual(m["by_style"]["solid"]["after"]["count"], 423)
            self.assertEqual(m["by_style"]["dashed"]["after"]["count"], 836)
            self.assertEqual(m["by_region"]["first"]["after"]["count"], 209)
            self.assertEqual(m["status_counts"]["short_unresolved"], 70)
            self.assertEqual(m["status_counts"]["unpaired_unchanged"], 4)
            self.assertIn({"p": 2, "lines": [1008, 1015]}, m["overlap_pairs"])
            self.assertTrue(m["diagnostic_only"])
            self.assertFalse(m["cap_identifiable"])
            self.assertNotIn(tmp, output.read_text())
            self.assertNotIn(b"\r", output.with_name("comparison.csv").read_bytes())
            for r in rows:
                if r["style"] == "solid" or r["status"] in (
                        "short_unresolved", "unpaired_unchanged"):
                    self.assertEqual(r["before"], r["after"])


if __name__ == "__main__":
    unittest.main()
