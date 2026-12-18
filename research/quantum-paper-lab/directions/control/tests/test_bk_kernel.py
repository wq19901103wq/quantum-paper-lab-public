import csv
import json
import math
import tempfile
import unittest
from pathlib import Path

from scripts import bk_kernel as bk


class Kernel(unittest.TestCase):
    def test_trace_and_overlap(self):
        grid = [i/10 for i in range(-80, 81)]
        def integral(w):
            return math.fsum(w(x, p) for x in grid for p in grid)/100
        initial = bk.surface(1)
        for s in (bk.S, 1+bk.LOSS):
            w = bk.surface(1+2*s)
            self.assertAlmostEqual(integral(w), 1, places=10)
            f = math.pi*integral(lambda x, p: initial(x, p)*w(x, p))
            self.assertAlmostEqual(f, bk.fidelity(s, 160), places=10)
        zero, density = bk.conditional()
        self.assertGreater(density, 0)
        self.assertAlmostEqual(integral(zero), 1, places=10)
        self.assertAlmostEqual(integral(bk.surface(bk.B, mass=bk.B)), bk.B, places=10)
        self.assertAlmostEqual(integral(bk.surface(1, 1.5/math.sqrt(bk.B))), 1, places=10)

    def test_full_projection(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'metrics.json'
            bk.run(out)
            data = json.loads(out.read_text())
            self.assertFalse(data['paper_reproduced'])
            for key in ('classical', 'quantum'):
                self.assertLessEqual(abs(data[key]['delta']), .00005)
            self.assertAlmostEqual(data['height']['center'], data['coordinates']['center'])
            self.assertAlmostEqual(data['quantum']['top'][0]['max_px'], 68.994136, places=5)
            with out.with_name('comparison.csv').open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 7210)
            for key, count in zip(('input','quantum','height','coordinates','zero'), (2,989,0,804,1248)):
                subset = [r for r in rows if r['case']==key]
                self.assertEqual([int(r['offset_px']) for r in subset], list(bk.U)*2)
                self.assertEqual(sum(float(r[k])>12 for r in subset
                                     for k in ('paper_to_calc_px','calc_to_paper_px')), count)
