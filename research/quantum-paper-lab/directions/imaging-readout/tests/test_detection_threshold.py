import itertools
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_threshold as d
import detection_window as window


class ThresholdTests(unittest.TestCase):
    def test_density_intersection(self):
        self.assertAlmostEqual(d.crossing(0., 2., 4., 2.), 2.)
        t = d.crossing(-4., 1., 6., 3.)
        self.assertAlmostEqual(math.exp(-.5*(t+4)**2), math.exp(-.5*((t-6)/3)**2)/3)
        with self.assertRaises(ValueError):
            d.crossing(0., 1., .1, 100.)

    def test_sweep_against_direct_classification(self):
        scores = np.array([0., 1., 1., 2., 2., 3.])
        for truth in itertools.product([False, True], repeat=6):
            if not any(truth) or all(truth):
                continue
            y = np.array(truth)
            counts, totals, legal = d.rates(y, np.array([2, 4]))
            expected = [(sum((scores > t) & ~y), sum((scores <= t) & y))
                        for t in [-1., 0., 1., 2., 3.]]
            np.testing.assert_array_equal(counts[:, legal].T, expected)
            np.testing.assert_array_equal(totals, [sum(~y), sum(y)])

    def test_zero_and_two_scales(self):
        result = d.distance(np.array([[0, 5], [2, 20]]), np.array([100, 200]),
                            np.array([.05, .01]), np.array([30, 31]))
        self.assertTrue(np.isinf(result[0, 0]))
        np.testing.assert_allclose(result[:, 1], [0., 31.])
        self.assertAlmostEqual(result[1, 0], 0.)

    def test_separate_calibration(self):
        rng = np.random.default_rng(1215)
        y = rng.random((120, 1600)) < .55
        scores = rng.normal(size=y.shape) + y * 2.
        bits, _, params = d.pack(scores, y, 1.)
        scores[20:] *= 3
        bits2, _, new = d.pack(scores, y, 1.)
        np.testing.assert_array_equal(bits, bits2)
        np.testing.assert_allclose(params[:4], new[:4])
        self.assertNotEqual(params[7], new[7])

    def test_all_pairs(self):
        import csv
        with d.REF.open() as f:
            ref = {(r['method'], int(r['exposure_ms']), r['kind']):
                   (10**(-float(r['y_pt'])/float(r['pt_per_decade'])), float(r['pt_per_decade']))
                   for r in csv.DictReader(f)}
        old = d.records()
        with np.load(d.RANKS) as data:
            rows = [d.compare(data, ref, old[v, ms], v, ms)
                    for v in d.VARIANTS for ms in d.EXPOSURES]
        self.assertEqual([sum(r[n+'_joint'] for r in rows) for n in ('old','gaussian','bound')],
                         [2, 4, 16])
        for r in rows:
            self.assertLessEqual(r['bound_max_pt'], min(r['old_max_pt'], r['gaussian_max_pt']))
            self.assertEqual(r['bound_joint'], int(r['admissible'] > 0))

    def test_exposure_units_and_intercept(self):
        times = [5, 15, 25, 55]
        slope, bias, origin = window.slopes(times, [(2.+t*2.8)/.11 for t in times])
        self.assertAlmostEqual(slope, 2800.)
        self.assertAlmostEqual(bias, 2.)
        self.assertGreater(origin, slope)

    def test_frame_budget_and_shape(self):
        with np.load(window.INPUT) as data:
            self.assertEqual(len(data.files), 26)
            for w in (41, 81):
                self.assertEqual(data[f'psf{w}'].shape, (w, w))
            for ms in window.EXPOSURES_MS:
                self.assertEqual(data[f'image{ms}'].shape, (1024, 1024))
                self.assertEqual(data[f'labels{ms}'].shape, (1600,))


if __name__ == "__main__":
    unittest.main()
