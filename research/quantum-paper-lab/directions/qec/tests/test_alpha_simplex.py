import csv
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import alpha_readout
import alpha_simplex as simplex


class SimplexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.metrics, cls.rows, cls.caption,
         cls.d1, cls.d1348) = simplex.simulate()

    def test_closed_form_matches_simpson(self):
        for z in (-1.2, -.5, 0., .3, .8, 1.2):
            for s in range(3):
                self.assertLess(abs(simplex.density(z, s) -
                                    alpha_readout.density(z, s)), 1e-10)

    def test_halfplane_equivalence(self):
        P = [Fraction(6, 10), Fraction(3, 10), Fraction(1, 10)]
        p, t, s = Fraction(4, 10), Fraction(5, 100), 1
        a = [((p+t-1) if i == s else (p+t))*P[i] for i in range(3)]
        b = [((1-p+t) if i == s else -(p-t))*P[i] for i in range(3)]
        w = [Fraction(3, 10), Fraction(4, 10), Fraction(3, 10)]
        q = w[s]*P[s]/sum(w[i]*P[i] for i in range(3))
        self.assertTrue(abs(q-p) <= t)
        self.assertGreaterEqual(sum(a[i]*w[i] for i in range(3)), 0)
        self.assertGreaterEqual(sum(b[i]*w[i] for i in range(3)), 0)
        w[1] = Fraction(1, 10)
        q = w[s]*P[s]/sum(w[i]*P[i] for i in range(3))
        self.assertFalse(abs(q-p) <= t)
        self.assertTrue(any(sum(c[i]*w[i] for i in range(3)) < 0
                            for c in (a, b)))

    def test_clipping_and_degenerate_line(self):
        A, B, C = simplex.halfplane([Fraction(1), 0, 0])
        poly = simplex.feasible_polygon([(A, B, C)])
        self.assertEqual(len(poly), 3)
        self.assertAlmostEqual(min(x for x, _ in poly), 0.)
        # A constant constraint (1>=0) and a parallel duplicate do not crash.
        poly = simplex.feasible_polygon([
            (Fraction(1), Fraction(0), Fraction(-1, 5)),
            (Fraction(2), Fraction(0), Fraction(-2, 5)),
            (Fraction(0), Fraction(0), Fraction(1))])
        self.assertEqual(len(poly), 3)
        self.assertAlmostEqual(min(x for x, _ in poly), .2)
        self.assertEqual(simplex.feasible_polygon([
            (Fraction(0), Fraction(0), Fraction(-1))]), [])

    def test_caption_recomputed(self):
        c = self.metrics['caption_prior']
        self.assertEqual((c['n'], c['passed']), (1035, 833))
        self.assertEqual([c['by_state'][str(s)]['passed'] for s in range(3)],
                         [345, 248, 240])
        self.assertAlmostEqual(c['max_abs_error'], .3825219, places=6)
        self.assertFalse(self.metrics['paper_reproduced'])

    def test_contradiction(self):
        self.assertEqual(simplex.feasible_polygon([(0, 0, -1)]), [])

    def test_polygon_and_candidates(self):
        region = self.metrics['feasible_region']
        self.assertTrue(region['nonempty'])
        self.assertEqual(region['constraints'], 2070)
        proj = region['projection']
        lo, hi = proj['w2']
        self.assertLess(lo, .001)
        self.assertGreater(hi, .001)
        self.assertLess(hi, .005)
        self.assertLess(hi, .001348)
        self.assertFalse(region['w2_candidates']['0.005']['exists'])
        self.assertTrue(region['w2_candidates']['0.001']['exists'])
        self.assertFalse(region['w2_candidates']['0.001348']['exists'])
        for key in ('w0', 'w1'):
            self.assertLess(proj[key][0], proj[key][1])
        s = self.metrics['symmetric_diagnostics']
        self.assertEqual(s['0.005']['passed'], 833)
        self.assertEqual(s['0.001']['passed'], 1035)
        self.assertTrue(s['0.001']['passes_all'])
        self.assertLess(s['0.001']['max_abs_error'], .0031246)
        self.assertEqual(s['0.001348']['passed'], 889)
        self.assertFalse(s['0.001348']['passes_all'])

    def test_outputs_utf8_lf(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            simplex.write_outputs(out, self.metrics, self.rows, self.caption,
                                  self.d1, self.d1348)
            raw = out.read_bytes()
            self.assertNotIn(b'\r', raw)
            self.assertTrue(raw.endswith(b'\n'))
            csv_bytes = out.with_name('comparison.csv').read_bytes()
            self.assertNotIn(b'\r', csv_bytes)
            lines = csv_bytes.decode('utf-8').splitlines()
            self.assertEqual(len(lines), 1036)
            fields = csv.DictReader(lines).fieldnames
            self.assertIn('caption_passed', fields)


if __name__ == '__main__':
    unittest.main()
