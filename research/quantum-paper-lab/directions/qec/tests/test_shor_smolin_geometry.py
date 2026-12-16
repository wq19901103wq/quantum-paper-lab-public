import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import shor_smolin_geometry as geo


class CoordinateTest(unittest.TestCase):
    def test_vertical_interval(self):
        self.assertAlmostEqual(geo.vertical_gap(1, 921, 1424), 17.99474063, places=6)
        self.assertEqual(geo.vertical_gap(1, 921, geo.ordinate(1, 921)), 0)
        self.assertFalse(geo.intersects(1, 921, 1424, .5))

    def test_monotonicity_and_coverage(self):
        with geo.ARCHIVE.open() as f:
            rows = [(int(k), float(x), float(y)) for k, x, y in list(csv.reader(f))[1:]]
        for k in range(1, 8):
            grid = [geo.ordinate(k, x) for x in range(572, 2034)]
            self.assertTrue(all(a >= b for a, b in zip(grid, grid[1:])))
        misses = list(geo.diagnose(rows))
        self.assertEqual(len(misses), 182)
        for key, count in [('rounding', 12), ('horizontal_and_width', 41),
                           ('rounding_and_width', 51), ('radial', 85), ('rounding_and_radial', 96)]:
            self.assertEqual(sum(r[key] for r in misses), count)
        for section, total, outside in [('B_to_C', 35, 5), ('after_C', 13, 0), ('dash', 134, 81)]:
            cells = [r for r in misses if r['section'] == section]
            self.assertEqual(len(cells), total)
            self.assertEqual(sum(not r['rounding_and_radial'] for r in cells), outside)
        self.assertTrue(all((not r['rounding_and_width'] or r['rounding_and_radial']) for r in misses))
