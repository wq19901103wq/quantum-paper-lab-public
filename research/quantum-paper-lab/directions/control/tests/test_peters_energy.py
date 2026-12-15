import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import peters_energy as pe


class EnergyTest(unittest.TestCase):
    def test_draws(self):
        data = np.array([[1, 7, 3, 2, 5], [8, 6, np.nan, 2, 9.]])
        actual = pe.estimate(data, np.random.default_rng(4026), draws=501)[1]
        rng = np.random.default_rng(4026)
        expected = [np.nanmean(data[:, rng.integers(5, size=5)], axis=1) for _ in range(501)]
        np.testing.assert_allclose(actual, expected, atol=1e-13, rtol=0)

    def test_seed_variance(self):
        points = np.array([1., 3., 3.5, 8., 9.])
        replicas = np.random.default_rng(7).normal(points, size=(100, 5))
        i, j = np.triu_indices(5, 1)
        noise = (replicas[:, i] - replicas[:, j]).var(axis=0, ddof=1)
        reference = ((points[i]-points[j])**2-noise).mean()/10
        self.assertAlmostEqual(pe.aggregate(points, replicas)[2][0], reference)
        self.assertEqual(pe.aggregate(points[:1], replicas[:, :1])[2][0], 0)
        self.assertEqual(pe.aggregate(points*0, replicas)[2][0], 0)

    def test_zero_contrast(self):
        self.assertEqual(pe.compare(2., np.zeros(4), [(0., 4)], 10), (2., 0., 2., 2.))

    def test_survivor_mask(self):
        z = {'a/b/energy20': np.array([[1., 2., np.nan]]),
             'a/b/retained': np.array([[True, False, False]]),
             'a/b/energy_time_mean': np.array([[4., np.nan, np.nan]])}
        x, _ = pe.input_data(z, 'a', 'author', None)
        np.testing.assert_array_equal(np.nanmean(x, axis=1), [1., 1.5, 4.])
        z['a/b/energy_time_mean'][0, 1] = 2.
        with self.assertRaises(ValueError):
            pe.input_data(z, 'a', 'author', None)
