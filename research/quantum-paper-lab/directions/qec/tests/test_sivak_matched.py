from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
try:
    import numpy as np
    import sivak_matched as experiment
    import sivak_matched_analysis as analysis
    import sivak_precision as precision
    import sivak_reference as reference
    import sivak_seeds as seeds
    from sivak_precision_analysis import METRICS
    from sivak_threshold import EXTRA
except ModuleNotFoundError as error:
    if error.name not in ('numpy', 'scipy', 'pymatching', 'stim'):
        raise
    raise unittest.SkipTest('Install the Stim training dependencies') from error


class TestMatchedTriplet(unittest.TestCase):
    def test_new_blocks_and_old_streams(self):
        ideal = list(experiment.ideal_plan())
        self.assertCountEqual(ideal, [
            (d, 0, -1, 600_000_000+100_000*d+j, 2**power)
            for d, blocks, power in [(11, 36, 20), (13, 12, 22), (15, 12, 24)]
            for j in range(blocks)])
        jobs = list(experiment.plan(experiment.NEW, experiment.OUTPUT))
        double = {210, 220, 230, 250, 270, 290, 310, 330, 340}
        expected = []
        for group, offset in [('A', 40_000), ('B', 50_000)]:
            for r in (3, 4):
                key = 100_000_000*r+11_900_000
                for t in range(210, 341, 10):
                    path = experiment.OUTPUT/group/f'r{r}'/'P30_d11'/f'rates_{t}.npy'
                    expected.append(((11, r, t, key+offset+t, 2**(20+(t in double))), path))
        self.assertCountEqual(jobs, expected)
        new = {job[3] for job in ideal} | {job[3] for job, _ in jobs}
        self.assertEqual(len(new), 116)
        old = {seeds.base_seed(0, 11)+29_999}  # d11 uses the pilot's original floor.
        old.update(72_000_000+100*d+j for d in (13, 15) for j in range(EXTRA[d]))
        old.update(job[3] for job in precision.plan())
        old.update(job[3] for job in reference.plan())
        old.update(job[3] for job, _ in seeds.plan())
        old.update(seeds.base_seed(r, d)+offset+t for r in (1, 2) for d in (11, 13, 15)
                   for offset in (40000, 50000) for t in seeds.EXTENDED)
        self.assertEqual(len(old), 451)
        self.assertTrue(new.isdisjoint(old))

    def test_shared_reference_with_unequal_budgets(self):
        def cached(job, folder):
            return SimpleNamespace(digest=str(job[0]), failures=1, shots=job[-1])

        # The two larger distances already have an independent twelve-block repeat.
        small = (np.ones((8, 1, 14), int), np.ones((1, 14), int),
                 np.array([100]), np.array([12*2**20]))
        large = (np.ones((8, 2, 14), int), np.ones((2, 14), int),
                 np.array([200, 300]), np.array([12*2**22, 12*2**24]))
        with (patch.object(analysis, 'previous', return_value=()),
              patch.object(analysis, 'additional', return_value=()),
              patch.object(analysis, 'observations', side_effect=[small, large]),
              patch('sivak_reference_analysis.cached', cached)):
            data = analysis.matched_panels()
        for panel in data.values():
            self.assertIs(panel[0], data['pooled'][0])
            self.assertIs(panel[1], data['pooled'][1])
        np.testing.assert_array_equal(data['original'][2], [100, 212, 312])
        np.testing.assert_array_equal(data['repeat'][2], [36, 12, 12])
        np.testing.assert_array_equal(data['pooled'][2], [136, 224, 324])
        np.testing.assert_array_equal(data['pooled'][3], [48*2**20, 36*2**22, 36*2**24])

    def test_independent_key_means_before_ratios(self):
        pairs = np.array([[1., 2., 3.], [1., 2., 3.], [3., 4., 6.], [3., 4., 6.]])
        rows = {r['metric']: r for r in analysis.training_bands(pairs, 'caption')}
        self.assertCountEqual(rows, METRICS)
        # Two low and two high keys per distance give binomial multiplicities.
        means = np.repeat(np.linspace(pairs[0], pairs[-1], 5), [16, 64, 96, 64, 16], axis=0)
        samples = [*means.T]
        for i, j in [(0, 1), (0, 2), (1, 2)]:
            samples.append(means[:, j, None]/means[None, :, i]-1)
        for metric, data in zip(METRICS, samples, strict=True):
            row = rows[metric]
            self.assertEqual(row['noise'], 'training_keys')
            self.assertEqual(row['draws'], data.size)
            np.testing.assert_allclose([row['low'], row['median'], row['high']],
                                       np.quantile(data, [.025, .5, .975]))

    def test_change_order_and_minimum_window(self):
        np.testing.assert_allclose(analysis.changes(np.array([[2., 3., 4.5], [4., 2., 1.]])),
                                   [[.5, 1.25, .5], [-.5, -.75, -.5]])
        # For a gap proportional to exp(-a t), the centred slope is 10 sinh(a).
        slopes = np.array([[1., 2., 3.]]*5+[[3., 4., 6.]]*4)
        q = 1-.2*np.exp(-np.arcsinh(slopes[..., None]/10)*np.arange(14))
        scatter = np.ones((3, 2, 12))
        mask = np.zeros((1, 1, 12), bool)
        mask[..., :4] = True
        self.assertFalse(list(analysis.fit_rows(q, mask, scatter)))
        mask[..., 4] = True
        rows = {r['source']: r for r in analysis.fit_rows(q, mask, scatter)
                if r['method'] == 'caption'}
        np.testing.assert_allclose([rows['all'][m] for m in METRICS], [2., 3., 4.5, .5, 1.25, .5])
        for source in ('r1', 'A1'):
            for metric in METRICS[3:]:
                self.assertIsNone(rows[source][metric])
                self.assertIsNone(rows[source][f'delta_{metric}'])
