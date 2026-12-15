import csv
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ppm_markers as fig


class MarkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = fig.samples()
        with (fig.SOURCE/'reference.csv').open(encoding='utf-8') as stream:
            cls.ref = list(csv.DictReader(stream))
        cls.rows = fig.compare(cls.samples,cls.ref)

    def test_matched_pixels(self):
        self.assertEqual(len(self.rows),40)
        for p in self.ref:
            self.assertLess(abs(float(p['N_read'])-int(p['L'])**2),1)
            self.assertLess(abs(float(p['midpoint_delta_pt'])),.04)
            self.assertLess(float(p['bar_top']),float(p['y_pt']))
            self.assertGreater(float(p['bar_bottom']),float(p['y_pt']))

    def test_sizes_and_reuse(self):
        self.assertEqual(sum(x['L']==32 for x in self.samples),2000)
        self.assertEqual(len(self.samples),20000)
        self.assertEqual(sum(r['compatible'] for r in self.rows),1)
        self.assertTrue(all(r['assembled']==1000 for r in self.rows))
        r = next(r for r in self.rows if r['dataset']=='paper-rect' and r['N']==1024 and r['panel']=='a')
        self.assertAlmostEqual(r['paper'],34.37197,5)
        self.assertAlmostEqual(r['local'],38.528)
        self.assertAlmostEqual(r['delta'],4.15603,5)

    def test_incomplete_or_duplicated(self):
        with self.assertRaises(ValueError):
            fig.compare(self.samples[:-1],self.ref)
        with self.assertRaises(ValueError):
            fig.compare(self.samples,self.ref[1:])
        with self.assertRaises(ValueError):
            fig.compare(self.samples,[*self.ref,self.ref[0]])
