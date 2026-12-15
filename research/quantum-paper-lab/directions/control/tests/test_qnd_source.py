import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from qnd_source import run, bounds, certificate, k


class SourceTests(unittest.TestCase):
    def test_identity_for_quadratic(self):
        rows = {}
        for i, x in enumerate([.5, 1., 2., 3., 4.]):
            t = k(x)
            rows[i] = x, ((2*t*t-3*t+4)/(2*t*x*x))**.5
        result = certificate(rows, [0,1,2,4])
        self.assertLess(result['upper'], 1e-12)
        self.assertFalse(result['excludes_3pct_with_rounding'])
        for actual, expected in zip(result['coefficients'], (2,-3,4)):
            self.assertAlmostEqual(actual, expected)

    def test_distinct_abscissas(self):
        with self.assertRaises(ValueError):
            bounds([(1,1)]*4, .0005)

    def test_paths_and_lower_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(Path(tmp)/'metrics.json')
            with (Path(tmp)/'comparison.csv').open() as f:
                points = list(csv.DictReader(f))
        self.assertEqual(len(points),314)
        self.assertEqual(sum(int(x['sampled']) for x in points),296)
        for x in points:
            self.assertLess(abs(float(x['formula'])/float(x['gwinc'])-1),1e-9)
            if x['curve'] != 'fixed':
                self.assertEqual(x['passed'],'1')
        self.assertEqual(r['curves']['fixed']['passed'],16)
        self.assertEqual(len(r['curves']['fixed']['extra_lines']),16)
        for name, cert in r['certificates'].items():
            self.assertTrue(cert['excludes_3pct_with_rounding'])
            self.assertGreater(cert['lower_with_rounding'],.03)
            self.assertLess(cert['lower_with_rounding'],cert['lower'])
            if name != 'old_sample':
                self.assertAlmostEqual(cert['lower'], cert['upper'], 12)
                self.assertEqual(cert['checked'],116 if name=='inside_frame' else 117)

    def test_sub_sql_intervals(self):
        from qnd_optics import fig4_curve
        with tempfile.TemporaryDirectory() as tmp:
            result = run(Path(tmp)/'metrics.json')
        for mode, band in result['sub_sql'].items():
            self.assertLess(abs(band['gamma_formula']-.32), .005)
            for edge in band['edges']:
                x = edge['predicted']
                self.assertAlmostEqual(x*fig4_curve(x,mode),1.,places=13)
                self.assertEqual(edge['bracketed'], mode == 'si')
                self.assertEqual(abs(edge['relative_amplitude_error']) <= .03, mode == 'si')
        for ratio in result['width_ratios'].values():
            self.assertTrue(0 < ratio < 1)
