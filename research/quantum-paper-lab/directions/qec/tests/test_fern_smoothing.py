"""Check the two rendering predictions without using the Bernstein sum as an oracle."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import fern_smoothing as fs


def de_casteljau(values, t):
    while len(values) > 1:
        values = [(1-t)*a+t*b for a,b in zip(values, values[1:])]
    return values[0]


class Rendering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((fs.ROOT/'fern-smoothing-20261217/metrics.json').read_text())

    def test_controls(self):
        for fig, new in ((2,13), (4,44)):
            controls = self.data['curves'][str(fig)]['controls']
            self.assertEqual([c['m'] for c in controls], list(range(1,101)))
            self.assertEqual(sum(c['source']=='new' for c in controls), new)
            recomputed = fs.dep.threshold(5,3) if fig==2 else fs.two.threshold(3)
            self.assertAlmostEqual(controls[2]['threshold'], recomputed, places=14)
            self.assertTrue(all(0 < c['threshold'] < .25 for c in controls))

    def test_independent_recursion_and_both_frames(self):
        for row in self.data['comparisons']:
            fig, m = row['figure'], row['m']
            values = [c['threshold'] for c in self.data['curves'][str(fig)]['controls']]
            t = (m-1)/99
            p = de_casteljau(values,t)
            self.assertAlmostEqual(p,fs.bezier(values,t),places=14)
            self.assertAlmostEqual(p,row['bezier'],places=14)
            self.assertEqual(row['threshold'], values[m-1])
            lo, span = (.06365,.00009) if fig==2 else (.113905,.00004)
            self.assertEqual(round((p-lo)*4452/span+420),row['v2_y'])
            self.assertEqual(round((p-lo)*4000/span),round((row['paper']-lo)*4000/span))
            self.assertLess(abs(p-row['paper']),span/8000)
            self.assertLess(abs(p-row['v2_p']),span/8904)

    def test_physical_results_stay_separate(self):
        self.assertFalse(self.data['paper_reproduced'])
        for fig, first, count, raw, drawn in ((2,20,10,51,52), (4,51,2,74,74)):
            rows = [r for r in self.data['comparisons'] if r['figure']==fig]
            self.assertEqual([r['m'] for r in rows],list(range(first,101)))
            self.assertEqual(sum(abs(r['raw_delta'])<=r['tolerance'] for r in rows),count)
            self.assertEqual(max(rows,key=lambda r:r['threshold'])['m'],raw)
            for key in ('bezier','paper'):
                self.assertEqual(max(rows,key=lambda r:r[key])['m'],drawn)
            self.assertEqual(rows[-1]['threshold'],rows[-1]['bezier'])

    def test_nonmonotone_difference(self):
        rows = {r['m']:r for r in self.data['comparisons'] if r['figure']==2}
        self.assertGreater(rows[30]['threshold'],rows[84]['threshold'])
        for key in ('bezier','paper'):
            self.assertLess(rows[30][key],rows[84][key])

    def test_clipping_after_sampling(self):
        values = [c['threshold'] for c in self.data['curves']['4']['controls']]
        self.assertGreater(values[49],.113905)
        entry = fs.clipped_start(values)
        self.assertEqual(entry,self.data['curves']['4']['entry'])
        self.assertAlmostEqual(entry['m'],50.67005857,places=7)
        self.assertEqual(round(entry['v3_x']),1690)
        self.assertEqual(round(entry['v2_x']),1212)


if __name__ == '__main__':
    unittest.main()
