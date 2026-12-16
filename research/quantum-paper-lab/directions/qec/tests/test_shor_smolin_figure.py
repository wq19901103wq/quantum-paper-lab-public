import csv
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import shor_smolin_figure as fig
from shor_smolin import yield_rate


class FigureTest(unittest.TestCase):
    def test_axes_and_hashing_limit(self):
        self.assertEqual(fig.compare(1, 572, 2345)[3:5], (.8095, 1e-6))
        row = fig.compare(1, 2033, 880)
        f = row[3]
        self.assertAlmostEqual(f, .815)
        self.assertAlmostEqual(row[5], 1+f*math.log2(f)+(1-f)*math.log2((1-f)/3))
        self.assertTrue(row[-1])
        self.assertFalse(fig.compare(1, 915, 2311)[-1])

    def test_visible_vertices_and_geometry(self):
        with fig.ARCHIVE.open() as stream:
            rows = [(int(k), float(x), float(y)) for k, x, y in list(csv.reader(stream))[1:]]
        self.assertEqual(len(rows), 832)
        self.assertEqual(sum(fig.compare(*p)[-1] for p in rows), 609)
        for k, x, y in rows:
            row = fig.compare(k,x,y)
            self.assertAlmostEqual(row[5], yield_rate(k,row[3]), places=13)
        controls = list(fig.spline_check(rows))
        self.assertEqual([sum(p[0] == k for p in controls) for k in [1,3,5,7]], [16,10,10,6])
        self.assertTrue(all(p[-1] for p in controls))
