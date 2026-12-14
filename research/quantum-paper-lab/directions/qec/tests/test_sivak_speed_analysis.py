import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_speed_analysis as speed
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestSpeedAnalysis(unittest.TestCase):
    def test_join_uses_late_counts_once_and_keeps_one_reference(self):
        floor = (np.arange(7), np.full(7, 1000))
        def counts(epochs, sign):
            t = np.broadcast_to(epochs, (7, len(epochs)))
            return (np.broadcast_to(t*sign, (3, *t.shape)), t, *floor)
        main, late = counts(speed.WINDOW, 1), counts(speed.LATE, -1)
        hits, n, _, _ = speed.combine(main, late)
        np.testing.assert_array_equal(n[0], np.arange(100, 300, 10))
        np.testing.assert_array_equal(hits[1, 3], np.where(n[3] < 210, n[3], -n[3]))
        with self.assertRaises(ValueError):
            speed.combine(main, (*late[:3], floor[1]+1))

    def test_each_draw_has_its_own_overlap(self):
        x = np.broadcast_to(np.arange(8.), (3, 4, 7, 8)).copy()
        ok = np.ones_like(x, bool)
        ok[0, 1, 3, :2] = False
        ok[0, 2, 2, -1] = False
        ok[0, 1, 6, 4] = False
        ok[1, 2, 6] = False
        x[2] += 10
        _, _, keep = speed.support(x, ok)
        self.assertEqual(keep.sum(-1).min((1, 2)).tolist(), [4, 0, 8])
        for i in range(3):
            np.testing.assert_array_equal(speed.support(x[i], ok[i])[2], keep[i])

    def test_recorded_window(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            speed.analyze(speed.RESULT, path)
            result = json.loads((path/'metrics.json').read_text())
        self.assertEqual(result['common_epochs'], list(range(130, 190, 10)))
        self.assertEqual(result['new_eval_shots'], 102_236_160)
        row = next(x for x in result['slopes'] if (x['axis'], x['scope'], x['d']) ==
                   ('caption', 'common', 'all'))
        self.assertEqual(row['paper_n'], 42)
        self.assertAlmostEqual(row['mean'], .84064008, places=7)
        self.assertAlmostEqual(row['paper'], .83743528, places=7)
        self.assertFalse(any(x['scope'] == 'overlap' for x in result['slopes']))

    def test_late_records_match_budget_and_actual_centre_differences(self):
        obs = speed.observations(speed.RESULT, late=True)
        counts, trials, ideal, size = obs
        self.assertEqual(counts.shape, (3, 7, 9))
        self.assertEqual(3*trials.sum()-39*2**17, 531_628_032)
        self.assertEqual((ideal[-1], size[-1]), (39, 33_554_432))
        main = speed.observations(speed.RESULT)
        np.testing.assert_array_equal(counts[:, :3, :2], main[0][:, :3, -2:])
        np.testing.assert_array_equal(speed.combine(main, obs)[0][..., -9:], counts)
        with TemporaryDirectory() as tmp:
            for near in (False, True):
                q, ok = speed.trajectories(*obs, speed.reference(speed.LATE), near=near)
                result = speed.comparisons(q, ok, Path(tmp), np.array(speed.LATE)[1:-1])
                rows = [a for a in result['slopes'] if a['scope'] == 'common'
                        and a['axis'] == 'caption' and a['d'] == 15]
                shared = ok.all((0, 1))
                if shared.sum() < 5:
                    self.assertFalse(rows)
                    continue
                # Independently fit d=15 from the stored ten-cycle counts.
                f = counts[:, -1]/trials[-1]
                ratio = (1-(1-2*ideal[-1]/size[-1])**.1)/(1-(1-2*f)**.1)
                path = ratio**(1/8)
                gap = (1-path[:, 1:-1])[:, shared]
                y = 100*np.gradient(path, 10, axis=1)[:, 1:-1][:, shared]
                b = [np.linalg.lstsq(x[:, None], v, rcond=None)[0][0]
                     for x, v in zip(gap, y)]
                np.testing.assert_allclose([rows[0][f'r{i}'] for i in range(3)], b, rtol=1e-8)

    def test_extended_progress_from_saved_counts(self):
        obs = speed.observations(speed.RESULT, extend=True)
        for a, b in zip(obs[:2], speed.observations(speed.RESULT, late=True)[:2]):
            np.testing.assert_array_equal(a[..., :9], b)
        self.assertEqual(3*obs[1][:, 9:].sum()-15*2**17, 338_165_760)
        joined = speed.combine(speed.observations(speed.RESULT), obs)
        self.assertEqual(joined[0].shape, (3, 7, 25))
        epochs = np.arange(100, 341, 10)
        q, ok = speed.trajectories(*joined, speed.reference(epochs), near=True)
        gap = 1-q[..., 1:-1]
        ranges = [x[m] for x, m in zip(gap.reshape(28, -1), ok.reshape(28, -1))]
        lo, hi = max(a.min() for a in ranges), min(a.max() for a in ranges)
        select = ok & (gap >= lo) & (gap <= hi)
        np.testing.assert_array_equal(speed.support(gap, ok)[2], select)
        with TemporaryDirectory() as tmp:
            result = speed.comparisons(q, ok, Path(tmp), epochs[1:-1], by_progress=True)
        self.assertEqual(result['overlap_counts'], select.sum(-1).tolist())
        if select.sum(-1).min() < 5:
            self.assertFalse(result['slopes'])
            return
        y = np.gradient(q, 10, axis=-1)[..., 1:-1]*100
        b = np.array([np.linalg.lstsq(gap[i][select[i], None], y[i][select[i]],
                                      rcond=None)[0][0] for i in np.ndindex(4, 7)]).reshape(4, 7)
        trend = next(a for a in result['trends'] if a['axis'] == 'caption'
                     and a['metric'] == 'slope_per_two')
        self.assertAlmostEqual(trend['local'], np.polyfit(np.arange(7), b[1:].mean(0), 1)[0])
        self.assertAlmostEqual(trend['paper'], np.polyfit(np.arange(7), b[0], 1)[0])

    def test_late_mask_keeps_time_index_and_does_not_fill_missing_points(self):
        hits = np.full((3, 7, 9), 120)
        hits[1, 0, 4] = 250
        hits[2, 6, 0] = 24
        obs = (hits, np.full((7, 9), 10_000), np.full(7, 100), np.full(7, 10_000))
        paper = speed.reference(speed.LATE)
        with TemporaryDirectory() as tmp:
            for near, expected in [(False, [230, 240, 250, 260, 270, 280]),
                                    (True, [230, 240, 260, 270, 280])]:
                q, ok = speed.trajectories(*obs, paper, near=near)
                self.assertEqual(np.asarray(speed.LATE)[1:-1][ok.all((0,1))].tolist(), expected)
                # No draw can reach five shared epochs when ideal counts are zero.
                no_floor = (*obs[:2], np.zeros(7, int), obs[-1])
                stats = speed.sampling(no_floor, paper, Path(tmp), draws=50, near=near)
                self.assertEqual(stats['common_epoch_histogram'], [50]+[0]*7)
                self.assertEqual(stats['valid'], 0)

    def test_shared_reference_and_low_counts(self):
        hits = np.full((2, 3, 7, 13), 125)
        hits[0, 0, 0, 4] = 0
        hits[0, 1, 0, 2] = 140
        floors = np.full((2, 7), 75)
        floors[1, 0] = 24
        q, ok = speed.trajectories(hits, 10000, floors, 10000, speed.reference())
        self.assertFalse(ok[1, 1:, 0].any())
        self.assertTrue(ok[1, 1:, 1:].all())
        self.assertEqual(np.flatnonzero(~ok[0, 1, 0]).tolist(), [2, 3, 4])
        np.testing.assert_array_equal(q[0, 2, 1:], q[0, 3, 1:])
        for axis in speed.AXES:
            _, y = speed.coordinates(q, axis)
            self.assertLess(y[0, 2, 0, 0], 0)
            self.assertGreater(y[0, 2, 0, 2], 0)

    def test_pooled_fit_and_trend(self):
        x = np.arange(1., 8.)[:, None]
        b = speed.slopes(x, x**2, True)
        np.testing.assert_array_equal(b[:-1], x.ravel())
        self.assertAlmostEqual(b[-1], np.sum(x**3)/np.sum(x**2))
        np.testing.assert_allclose(speed.contrasts(b), [6, 1])

    def test_insufficient_support_does_not_expand_window(self):
        q = np.stack([speed.reference()]*4)
        ok = np.ones((4, 7, 11), dtype=bool)
        ok[1, 3, 4:] = False
        ok[2, 4, :4] = False
        with TemporaryDirectory() as tmp:
            result = speed.comparisons(q, ok, Path(tmp))
        self.assertEqual(result['common_epochs'], [])
        self.assertFalse(result['slopes'])

    def test_pilot_reconstructs_previous_paired_estimates(self):
        obs = speed.observations(speed.RESULT, 1)
        q, ok = speed.trajectories(*obs, speed.reference())
        previous = speed.read(speed.PILOT/'window', 'same_formula')
        paired = ok.all(0)
        self.assertEqual(paired.sum(), 67)
        common = speed.CENTRES[paired.all(0)]
        self.assertEqual(common.tolist(), list(range(130, 200, 10)))
        for axis in speed.AXES:
            orig = previous[previous.axis == axis]
            ref, local = speed.slopes(*speed.coordinates(q, axis), paired)
            np.testing.assert_allclose(local, orig.paired_slope)
            np.testing.assert_allclose(ref, orig.paired_paper)
        with TemporaryDirectory() as tmp:
            red = speed.digitized(common, Path(tmp))
            points = speed.read(Path(tmp), 'fig5c')
        refit = points[(points.scope == 'common') & (points.d == 'all')][0]
        self.assertEqual(refit.n, 49)
        self.assertAlmostEqual(red, 1.357162, places=6)
        self.assertAlmostEqual(refit.slope, 1.3540665, places=6)
