"""Checks for the translated d13/d15 comparison."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_embedded_analysis as analysis
    from sivak_embedded import Embedded, RUNS, EXTENDED, base_seed, measurement, source
    from sivak_speed import Repeat
    from sivak_stim import SOURCE, odd_probabilities
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestEmbedded(unittest.TestCase):
    def test_decay_keeps_negative_velocities(self):
        times = np.asarray(EXTENDED)
        gap = np.exp(np.array([-.011, .007])[:, None]*times)
        np.testing.assert_allclose(analysis.decay(gap), 10*np.sinh([.11, -.07]))
        gap[0, 0] = 0
        with self.assertRaises(ValueError):
            analysis.decay(gap)

    def test_omit_seed_at_both_distances(self):
        self.assertEqual(RUNS, tuple('A1 A2 A3 A4 B1 B2 B3 B4'.split()))
        keys = np.array([[1, 2], [2, 3], [3, 4], [8, 5]])
        pairs = np.vstack([keys, keys+2])
        rows = {r['source']: r for r in analysis.summaries('demo', pairs)}
        self.assertEqual(rows['r4']['d13'], 9)
        self.assertEqual(rows['all']['change_pct'], 0)
        self.assertAlmostEqual(rows['omit_r4']['change_pct'], 100/3)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare the three upstream modules first')
    def test_projection_and_detector_means(self):
        key = base_seed(1, 15)
        parent = Repeat(15, 30, source('A1').parent, key)
        child = Embedded(13, 30, run='A1', key=key)
        np.testing.assert_array_equal(child.model.omega, parent.model.omega[child.ix])
        np.testing.assert_array_equal(child.initial_controls(key), parent.initial_controls(key)[child.flat])
        for offset in (0, 40*499, 30000):
            draws = parent.perturbations(key+offset, parent.model.n_params)
            np.testing.assert_array_equal(child.perturbations(key+offset, child.model.n_params),
                                          draws[:, child.flat])
        for env in (child, parent):
            rates = np.random.default_rng(16).uniform(.0002, .01, (2, env.n))
            result = analysis.expected(env.d, rates, range(len(env.counts)))
            for p, predicted in zip(rates, result):
                dem = odd_probabilities(env.noisy(p))
                actual = np.bincount(env.group, weights=dem)/env.counts
                np.testing.assert_allclose(predicted, actual, rtol=0, atol=1e-14)

    @unittest.skipUnless(SOURCE.is_dir(), 'Prepare the three upstream modules first')
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            stats, rows = analysis.local(Path(tmp))
        self.assertEqual(stats['replay_pairs'], 8*14*100)
        self.assertLessEqual(stats['replay_max_abs_diff'], 1e-14)
        self.assertGreater(stats['trained_mean_abs_diff'], 0)
        means = {r['metric']: r for r in rows if r['source'] == 'all'}
        for d, other in (('d13', 'd15'), ('d15', 'd13')):
            key = 'detector_background' + d[1:]
            self.assertEqual(stats[key+'_max_abs_start_diff'], 0)
            self.assertEqual(means[key][d], means['detector'][d])
            self.assertNotEqual(means[key][other], means['detector'][other])

    def test_counts(self):
        jobs = [measurement(run, t) for run in RUNS for t in EXTENDED]
        self.assertEqual(len(set(j[3] for j in jobs)), 112)
        k, n, h, total = analysis.load_counts()
        old = analysis.observations(analysis.ENDPOINTS/'counts.csv')
        self.assertEqual(k.shape, (8, 2, 14))
        np.testing.assert_array_equal(n[:, 0], 2**22)
        np.testing.assert_array_equal(k[:, 1], old[0][:, 2])
        np.testing.assert_array_equal(n[:, 1], old[1][:, 2])
        np.testing.assert_array_equal(h, old[2][1:])
        np.testing.assert_array_equal(total, old[3][1:])
        self.assertFalse(np.array_equal(k[:, 0], old[0][:, 1]))
        band, draws = analysis.decoder_checks((k, n, h, total), *analysis.paper_data(), draws=31)
        self.assertGreater(draws['retained'], 0)
        self.assertEqual(sum(draws['by_point_count']), 31)
        self.assertEqual(len([b for b in band if b['source'] == 'all']), 9)
