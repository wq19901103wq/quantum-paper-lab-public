import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from colmenarez_plus_reference import pair


class ReferenceTest(unittest.TestCase):
    def test_shared_color_and_repeated_me(self):
        a, c = ("a", 3, 5), ("c", 3, 5)
        markers = {a: [(0.1, "UEA"), (0.05, "ME")], c: [(0.05, "ME")]}
        bars = {a: [(0.04, 0.06), (0.09, 0.11)], c: [(0.04, 0.06)]}
        r = pair(markers, bars)
        self.assertEqual(len(r), 2)
        self.assertAlmostEqual(r["rotated", "UEA", 3, 5][1], 0.01)
        bars[c] = [(0.045, 0.055)]
        with self.assertRaises(ValueError):
            pair(markers, bars)

    def test_incomplete_or_wrong_bar(self):
        key = "b", 3, 5
        markers = {key: [(0.003, "UEA")]}
        for bars in ({}, {key: []}, {key: [(0.001, 0.004)]}):
            with self.assertRaises(ValueError):
                pair(markers, bars)
