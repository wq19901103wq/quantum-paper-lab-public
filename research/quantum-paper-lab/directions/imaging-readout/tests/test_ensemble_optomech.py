"""The accelerated ABC must preserve the published histogram convention."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
from ensemble_optomech import abc_kernel, abc_reference


def test_histogram_edges_underflow_and_constant_observation():
    rng = np.random.default_rng(17)
    kernel = abc_kernel()
    for observed in (np.linspace(0, 16, 80, dtype=np.float32),
                     np.ones(80, dtype=np.float32)):
        hist, edges = np.histogram(observed, bins=16)
        library = np.vstack([observed, np.zeros(80), np.full(80, 30),
                             rng.choice(edges, (100, 80)),
                             rng.uniform(-2, 18, (100, 80))]).astype('float32')
        labels = -np.arange(1, len(library)+1, dtype=float)/10
        indices = np.arange(len(library))
        expected = abc_reference(library, labels, observed, indices)
        count, mean = kernel(np.sort(library, axis=1), labels, indices, edges, hist)
        assert count == len(expected) > 0
        np.testing.assert_allclose(mean, expected.mean(), rtol=0, atol=1e-12)


def test_no_acceptance_is_missing_not_zero():
    observed = np.linspace(0, 16, 80, dtype=np.float32)
    hist, edges = np.histogram(observed, bins=16)
    library = np.full((3, 80), -100, dtype=np.float32)
    labels = np.array([-1., -2., -3.])
    indices = np.arange(3)
    assert len(abc_reference(library, labels, observed, indices)) == 0
    count, mean = abc_kernel()(library, labels, indices, edges, hist)
    assert count == 0 and np.isnan(mean)
