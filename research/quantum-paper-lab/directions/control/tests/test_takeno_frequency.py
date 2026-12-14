"""Independent spectrum, interval coverage and output checks (standard library)."""
import csv
import subprocess
import tempfile
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import takeno_frequency as tf


class FrequencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.points = tf.load_points()
        cls.metrics, cls.rows = tf.run()

    def test_original_conditions_and_independent_spectrum(self):
        for mode, counts in (('circuit', (78, 588)), ('no_circuit', (59, 416))):
            original = self.metrics['modes'][mode]['original_conditions']
            self.assertEqual([original[k]['within'] for k in ('printed', 'angular')], list(counts))
        for r in self.points:
            x = r['x']
            loss = .00249+.00222*x
            eta = .998*.988**2*.99*.123/(.123+loss)
            theta = math.radians(float(r['series'].split('_')[0]))
            for k in (0., 1., 2*math.pi, 12., 1e5):
                if k == 0 and x == 1:
                    self.assertTrue(math.isinf(tf.spectrum(r, k, 0)))
                    continue
                omega = k*1e6/(299792458*(.123+loss)/.5)
                s = 1-eta*4*x/((1+x)**2+4*omega**2)
                a = 1+eta*4*x/((1-x)**2+4*omega**2)
                s, a = (s*math.cos(theta)**2+a*math.sin(theta)**2,
                        a*math.cos(theta)**2+s*math.sin(theta)**2)
                for noise in (0., tf.CIRCUIT):
                    expected = 10*math.log10(((s if r['series'].endswith('_s') else a)+noise)/(1+noise))
                    self.assertAlmostEqual(tf.spectrum(r, k, noise), expected, places=11)

    def test_all_components_and_common_boundaries(self):
        for noise in (0., tf.CIRCUIT):
            for r in self.points:
                intervals = tf.point_intervals(r, noise)
                for k in (0., .1, 1., 3., 6., 6.27, 6.29, 7., 9., 11., 20., 100., 1e8):
                    self.assertEqual(any(a <= k <= b for a, b in intervals),
                                     abs(tf.spectrum(r, k, noise)-r['paper']) <= tf.TOLERANCE)
        r = next(r for r in self.points if r['line'] == 1612)
        self.assertEqual(len(tf.point_intervals(r, 0)), 2)
        mode = self.metrics['modes']['circuit']
        self.assertEqual(len(mode['intervals']), 1)
        self.assertFalse(mode['contains_1'])
        self.assertTrue(mode['contains_2pi'])
        for b in mode['boundaries']:
            lo, hi = b['independent_bisection_bracket']
            self.assertLessEqual(hi-lo, 1e-12)
            self.assertLessEqual(abs(b['k']-(lo+hi)/2), tf.ROOT_ERROR)
            self.assertLessEqual(abs(b['max_excess_db']), 1e-11)
            self.assertEqual(b['inside']['within'], 588)
            self.assertLess(b['outside']['within'], 588)
        empty = self.metrics['modes']['no_circuit']
        self.assertEqual(empty['intervals'], [])
        first, second = empty['empty_intersection_witness']
        self.assertFalse(tf.intersect(first['intervals'], second['intervals']))

    def test_degenerate_roots_zero_pump_and_interval_union(self):
        self.assertEqual(tf.roots(0, 2, -4), [2.])
        self.assertEqual(tf.roots(1, -2, 1), [1.])
        self.assertEqual(tf.roots(1, 0, 1), [])
        self.assertEqual(tf.intersect([(0, 2), (5, 9)], [(1, 6)]), [(1, 2), (5, 6)])
        self.assertEqual(tf.point_intervals(self.points[0], 0), [(0., math.inf)])

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'one/metrics.json'
            subprocess.run([sys.executable, '-B', tf.__file__, '--output', str(output)], check=True)
            self.assertEqual(json.loads(output.read_text()), json.loads(json.dumps(self.metrics)))
            table = output.with_name('comparison.csv')
            with table.open() as fp:
                self.assertEqual(len(list(csv.DictReader(fp))), len(self.rows))
            for path in (output, table):
                self.assertNotIn(b'\r', path.read_bytes())


if __name__ == '__main__':
    unittest.main()
