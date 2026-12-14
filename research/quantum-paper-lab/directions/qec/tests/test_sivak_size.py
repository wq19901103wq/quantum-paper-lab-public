from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_size_analysis as size
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestSize(unittest.TestCase):
    def test_rates_are_not_training_snapshots(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            run = root/'r1/P30_d13'
            run.mkdir(parents=True)
            (run/'rates_0.npy').touch()
            self.assertFalse(size.has_snapshots(root))
            (run/'state.npz').touch()
            self.assertTrue(size.has_snapshots(root))

    def test_crossed_seeds_exclude_pilot_and_share_trials(self):
        a = np.arange(3)[:, None]
        b = a[1:]+2
        with patch.object(size, 'observations', side_effect=[(a, 2, 3, 4), (b, 2, 3, 4)]) as obs:
            self.assertEqual(size.paired_observations()[0].ravel().tolist(), [1, 2, 3, 4])
            self.assertEqual(obs.call_args.kwargs['paired_offset'], 50000)
        with patch.object(size, 'observations', side_effect=[(a, 2, 3, 4), (b, 2, 4, 4)]):
            with self.assertRaises(ValueError):
                size.paired_observations()

    def test_endpoint_is_ratio_after_averaging(self):
        b = np.ones((5, 8))
        b[1, 0], b[2, 0] = 1, 3
        b[1, 6], b[2, 6] = 3, 1
        b[3:, 6] = 2
        a = size.summary(b)
        self.assertEqual(a['A'][-3], 0)
        self.assertAlmostEqual(a['AB'][-3], 1/3)
        self.assertEqual(a['B-A'][-3], 1)
        self.assertEqual(a['AB'][-1], 1)

    def test_finite_difference_cancels_only_with_contiguous_centres(self):
        x = np.random.default_rng(2).uniform(.03, .2, (5, 7, 14))
        mask = np.ones(12, bool)
        for window in ([(0, 12)], [(0, 4), (5, 12)]):
            numerator = sum(5*(x[..., i]*x[..., i+1]-x[..., j]*x[..., j+1])
                            for i, j in window)
            b = size.fit(1-x, mask, 'caption')
            np.testing.assert_allclose(b[..., :-1], numerator/(x[..., 1:-1]**2*mask).sum(-1))
            mask[4] = False

    def test_exponential_fit_with_missing_centres_and_different_intercepts(self):
        gap = np.arange(1, 8)[:, None]*.02*np.exp(-.008*np.arange(14)*10)
        mask = np.ones((2, 1, 1, 12), bool)
        mask[1, ..., :3] = False
        q = np.broadcast_to(1-gap, (2, 5, 7, 14)).copy()
        q[1, ..., 1:4] = 1.1
        np.testing.assert_allclose(size.fit(q, mask, 'log_gap'), .8)

    def test_reject_fewer_than_five_centres_in_common(self):
        q = np.full((5, 7, 14), .8)
        ok = np.ones((5, 7, 12), bool)
        ok[1, 2, :4] = ok[4, 5, 4:8] = False
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'five'):
                size.compare(q, ok, Path(tmp))
            self.assertFalse((Path(tmp)/'slopes.csv').exists())

    def test_low_count_also_excludes_neighbouring_central_differences(self):
        # The last two middle-window speeds both use the observation at t=180.
        trials = np.full((7, 8), 10**6)
        floor = np.full(7, 25)
        counts = np.full((4, 7, 8), 25)
        paper = np.full((7, 8), .8)
        def eligible():
            q, ok = size.trajectories(counts, trials, floor, 2*trials[:, 0], paper)
            return size.select(q, ok, 'middle').ravel().tolist()
        self.assertEqual(eligible(), [True]*6)
        counts[2, -1, 6] = 24
        self.assertEqual(eligible(), [True]*4 + [False]*2)

    def test_equal_progress_need_not_be_simultaneous(self):
        q = np.broadcast_to(np.linspace(.76, .92, 14), (5, 7, 14)).copy()
        ok = np.ones((5, 7, 12), bool)
        ok[0, :, 8:] = False
        ok[1, :, :4] = False
        q[1] -= 4*(.92-.76)/13
        self.assertEqual(size.select(q, ok, 'late').sum(), 4)
        use = size.select(q, ok, 'progress')
        self.assertGreaterEqual(use.sum(-1).min(), 6)
        self.assertFalse(np.any(use & ~ok))
        self.assertFalse(np.array_equal(use[0], use[1]))

    def test_supplement_uses_each_epoch_once_and_rechecks_progress(self):
        def counts(epochs):
            trials = np.full((7, len(epochs)), 10**7)
            hits = np.empty((4, *trials.shape), dtype=int)
            return hits, trials, np.full(7, 10000), trials[:, 0]
        early, late = counts(size.EARLY), counts(size.EXTENDED)
        # Known q in the near region for every d, with different logical probabilities.
        def reference(t):
            return np.tile(1-.235*np.exp(-.004*(np.array(t)-100)), (7, 1))
        for obs, grid in [(early, size.EARLY), (late, size.EXTENDED)]:
            floor = (1-(1-2*.001)**.1)/2
            p = floor/reference(grid)**((size.DS[:,None]+1)/2)
            obs[0][:] = np.rint((1-(1-2*p)**10)*obs[1]/2)
        sample = size.resample
        with TemporaryDirectory() as tmp, patch.object(size, 'paired_observations', side_effect=[early, late]), \
                patch.object(size, 'reference', side_effect=reference), \
                patch.object(size, 'resample', side_effect=lambda *a, **kw: sample(*a, **kw, draws=10)):
            size.supplemental(Path(tmp))
            centres = size.read(Path(tmp)/'progress', 'centres')
            self.assertEqual(len(centres), 35*23)
            self.assertEqual(np.sum(centres.epoch == 210), 35)
            self.assertEqual(len(size.read(Path(tmp)/'middle', 'centres')), 35*6)
            self.assertEqual(set(size.read(Path(tmp)/'progress', 'sampling').method), {'caption'})

    def test_shared_floor_cancels_for_identical_runs(self):
        trial = np.full((7, 14), 10**7)
        floor = np.full(7, 10000)
        q = np.broadcast_to(np.linspace(.82, .94, 14), trial.shape)
        p = .001/q**((size.DS[:, None]+1)/2)
        counts = np.broadcast_to(np.rint(p*trial).astype(int), (4, *trial.shape))
        rows, info = size.resample((counts, trial, floor, trial[:, 0]), q, draws=50)
        self.assertEqual(info['retained']['floor'], 50)
        endpoint = {row['noise']: row for row in rows if row['source'] == 'B-A'
                    and row['method'] == 'caption' and row['metric'] == 'endpoint'}
        self.assertEqual((endpoint['floor']['low'], endpoint['floor']['high']), (0, 0))
        self.assertGreater(endpoint['policy']['high'], endpoint['policy']['low'])
