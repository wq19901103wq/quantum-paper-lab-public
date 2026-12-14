from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_threshold_analysis as analysis
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


def series(xs):
    x = np.array(xs)*analysis.TARGET
    return np.rec.fromarrays([np.arange(len(x))*10, x, 2*x, np.full(len(x), .002),
                              np.full(len(x), 30)], names='epoch,physical,plain_x,ler,failures')


class TestThreshold(unittest.TestCase):
    def test_invert_memory_error_for_three_readouts(self):
        for f in (1.e-6, .26):
            rates = (f/10, -np.expm1(np.log1p(-f)/10), analysis.per_cycle(f))
            for factor, rate in enumerate(rates):
                cycles = analysis.effective_cycles
                self.assertAlmostEqual(cycles(f, rate, factor), 10)
                self.assertLess(cycles(.99*f, 1.2*rate, factor), 10)
                self.assertGreater(cycles(1.01*f, .8*rate, factor), 10)

    def test_matching_requires_five_common_epochs_in_each_distance(self):
        points = [(t, .3, .2) for t in range(8)]
        local = {3: points[:6], 5: points[:5]}
        ref = {3: points[1:], 5: points[1:]}
        left, right, ds = analysis.matched_points(local, ref, [3, 5])
        self.assertEqual(ds, [3])
        self.assertEqual(left, points[1:6])
        self.assertEqual(left, right)

    def test_resampling_uses_shared_optimum_and_keeps_negative_speeds(self):
        counts = np.array([60, 99, 75, 78, 88, 90, 80, 70, 68])
        k = np.tile(counts, (3, 1))
        k[1, 0] = 24
        k[2, 4] = 24
        xy, xx, ok, rx, ry = analysis.reciprocal_terms(k, 10000, 3, np.ones((2, 6)))
        self.assertEqual(ok.tolist(), [True, False, False])
        self.assertEqual(rx.tolist(), [6, 0, 3])
        self.assertEqual(ry.tolist(), rx.tolist())
        a = series([1]*8)
        a.ler[:] = analysis.per_cycle(counts[1:]/10000)
        pts = analysis.speed_points(a, 3, analysis.per_cycle(.006), True, a.failures >= 25)
        _, x, y = np.array(pts).T
        self.assertTrue(any(y < 0))
        self.assertAlmostEqual(xy[0]/xx[0], (x@y)/(x@x))

    def test_same_trajectory_different_axis(self):
        a = series([2, .8, .7])
        b = analysis.on_axis(a, 'plain_x')
        np.testing.assert_array_equal(b.ler, a.ler)
        np.testing.assert_array_equal(b.physical, 2*a.physical)
        self.assertIsNotNone(analysis.first_time(a))
        self.assertIsNone(analysis.first_time(b))

    def test_no_common_interval(self):
        a = analysis.first_branch(series([2, 2.1, .8]))
        for branch in (a, series([3, 2.5])):
            result = analysis.estimate({3: branch, 5: series([2, .8])})
            self.assertEqual(result['reason'], 'no_common_interval')
            self.assertIsNone(result['within_5pct'])

    def test_passage_excludes_touch_and_records_return(self):
        a = series([2, 1, 2, 1, 1, .7])
        p = analysis.passages(a, analysis.TARGET)
        self.assertTrue(p['crossed_once'])
        self.assertEqual(analysis.first_time(a), 30)
        b = series([2, .9, 1.1, .8])
        p = analysis.passages(b, analysis.TARGET)
        self.assertFalse(p['crossed_once'])
        self.assertEqual((p['down'], p['up']), (2, 1))

    def test_no_derivative_across_gap_or_low_count(self):
        a = series([2, 1.9, 1.8, 1.7, 1.6, 1.5, 1.4])
        a.epoch[3:] += 10
        a.failures[6] = 24
        a.ler[2] = .0025
        pts = analysis.speed_points(a, 3, .001, True, a.failures >= 25)
        self.assertEqual([t for t, _, _ in pts], [10, 50])
        self.assertLess(pts[0][2], 0)

    @unittest.skipUnless((analysis.OUTPUT/'floor_d15_7.csv').is_file(), 'Requires extra samples')
    def test_new_samples_alone_and_reject_wrong_seed(self):
        _, floors, _ = analysis.load(analysis.OUTPUT, (30,))
        extra = analysis.extra_samples(analysis.OUTPUT, floors)
        for d, n in analysis.EXTRA.items():
            self.assertEqual(extra[d].shots, n*2**22)
            self.assertEqual(floors[d].shots, 2**22)
            self.assertEqual(extra[d].ler, analysis.per_cycle(extra[d].failures/extra[d].shots))
        with patch.object(analysis, 'read', return_value=floors[13]):
            with self.assertRaisesRegex(ValueError, 'independent block'):
                analysis.extra_samples(analysis.OUTPUT, floors)

    @unittest.skipUnless((analysis.OUTPUT/'pilot/P30_d15/completed.csv').is_file(),
                         'Requires paired training')
    def test_matched_controls_and_onset(self):
        src = analysis.OUTPUT
        fixed, shared, _ = analysis.load(src, (30,))
        pilot, floors, _ = analysis.load(src/'pilot', (30,))
        analysis.verify_pair(fixed, pilot, shared, floors, src/'pilot')
        pilot[30, 3].seed[1] += 1
        with self.assertRaisesRegex(ValueError, 'paired evaluations'):
            analysis.verify_pair(fixed, pilot, shared, floors, src/'pilot')
