"""Zero likelihood is allowed; a posterior with no support is not."""
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ensemble_author_test import bayes_mean


class BayesTests(unittest.TestCase):
    def test_zero_density_keeps_other_grid_points(self):
        # One Bernoulli success with uniform prior has mean 2/3, including
        # an exactly impossible likelihood at p=0.
        author = SimpleNamespace(compute_waiting_time=lambda x, omega, p: p + 0*x)
        actual = bayes_mean(author, np.ones((2, 1)), np.linspace(0, 1, 10001))
        np.testing.assert_allclose(actual, 2/3, atol=1e-8, rtol=0)

    def test_undefined_posterior_rejected(self):
        for value, message in [(0., 'No finite posterior'), (-1., 'Negative'), (np.nan, 'nonfinite')]:
            author = SimpleNamespace(compute_waiting_time=lambda x, omega, p: np.full(np.broadcast_shapes(x.shape, p.shape), value))
            with self.assertRaisesRegex(ValueError, message):
                bayes_mean(author, np.ones((1, 3)), np.linspace(0, 1, 11))


if __name__ == '__main__':
    unittest.main()
