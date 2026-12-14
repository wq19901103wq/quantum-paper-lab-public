from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_precision as decoder
    import sivak_precision_analysis as analysis
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestPrecision(unittest.TestCase):
    def test_new_streams_and_independent_window(self):
        jobs = list(decoder.plan())
        self.assertEqual(len(jobs), 135)
        self.assertEqual(len({job[3] for job in jobs}), len(jobs))
        self.assertEqual(sum(job[-1] for job in jobs), 905969664)
        for d in analysis.D:
            for run in range(1, 5):
                epochs = sorted(t for i, r, t, *_ in jobs if (i, r) == (d, run))
                self.assertEqual(epochs, sorted([*range(210, 331, 20), 220, 340]))

    def test_cached_measurement_requires_same_policy(self):
        job = next(decoder.plan())
        d, run, t, seed, n = job
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder/'rates.npy'
            np.save(source, [1.])
            row = dict(d=d, P=30, run=run, epoch=t, seed=seed, shots=n, failures=16,
                       ler=analysis.per_cycle(16/n), digest=decoder.sha256(source.read_bytes()).hexdigest())
            decoder.write_csv(folder/f'{seed}.csv', [row])
            with patch.object(decoder, 'snapshot', return_value=source):
                decoder.measure(job, folder)
                np.save(source, [2.])
                with self.assertRaisesRegex(ValueError, 'Incompatible'):
                    decoder.measure(job, folder)

    def test_pool_once_per_distance_and_use_correct_exponent(self):
        def obs(k, n, f, m):
            return (np.full((4, 3, 7), k), np.full((3, 7), n),
                    np.full(3, f), np.full(3, m))
        pooled = analysis.combine(obs(50, 100000, 30, 100000), obs(130, 200000, 60, 300000))
        q, _, mask = analysis.aligned(pooled, np.full((3, 7), .85), 'new20')
        expected = ((1-(1-2*90/400000)**.1)/(1-(1-2*180/300000)**.1))**(1/np.arange(6, 9))
        np.testing.assert_allclose(q[1:, :, 0], np.tile(expected, (4, 1)))
        self.assertEqual(mask.sum(), 5)

    def test_twenty_epoch_derivative_and_ratio_after_averaging(self):
        gap = np.linspace(.24, .12, 7)
        q = np.broadcast_to(1-gap, (5, 3, 7)).copy()
        q[1, 2] = 1-gap[::-1]
        b = analysis.values(q, np.ones(5, bool), 20, 'caption')
        self.assertAlmostEqual(b['paper'][0], .1*gap[1:-1].sum()/sum(gap[1:-1]**2))
        self.assertAlmostEqual(b['AB'][-1], -.5)

    def test_no_interval_for_underpopulated_observed_window(self):
        k = np.full((4, 3, 7), 100)
        k[2, 2, 0] = 24
        obs = k, np.full((3, 7), 100000), np.full(3, 50), np.full(3, 100000)
        tables = {name: [] for name in ('centres', 'fits', 'sampling')}
        with patch.object(analysis, 'intervals', return_value=([{}], {'retained': {'both': 7}})), \
                patch.object(analysis, 'reference', return_value=np.full((7, 7), .82)):
            result = analysis.compare(obs, 'new20', analysis.LATE[::2], tables)
        self.assertEqual(result['min_points'], 4)
        self.assertFalse(result['comparable'])
        self.assertEqual(result['sampling']['retained']['both'], 7)
        self.assertFalse(tables['sampling'] or tables['fits'])

    def test_short_endpoint_count_precedes_progress_filter(self):
        k = np.full((4, 3, 7), 100)
        k[3, 2, -1] = 0
        obs = k, np.full((3, 7), 100000), np.full(3, 50), np.full(3, 100000)
        rows, stats = analysis.intervals(obs, np.full((3, 7), .60), 'new20', draws=32)
        self.assertFalse(rows)
        self.assertEqual(stats['rejected'], {'low_count': 32, 'gap_only': 0})
        self.assertEqual(stats['most_frequent_low_policy_count'],
                         dict(run='B2', d=15, epoch=330, draws=32))
