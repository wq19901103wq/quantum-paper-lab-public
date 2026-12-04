"""Routing, angular preprocessing, physical gradients and checkpoint contents."""
import pickle
from pathlib import Path
import tempfile
import unittest

from qudit_snap_learning import (Config, PulseNetwork, atomic_pickle, hard_regions,
                                 physical_functions, sampling_weights, smooth_labels)
import jax
import jax.numpy as jnp
import numpy as np
import optax


class LearningTests(unittest.TestCase):
    def test_soft_and_hard_routing(self):
        x = jnp.array([[-.9], [-.45], [-.2], [.2], [.9]])
        np.testing.assert_array_equal(hard_regions(x[:, 0]), np.arange(5))
        for kind in ('moe', 'mr'):
            model = PulseNetwork((2,), kind, 5)
            params = model.init(jax.random.PRNGKey(1), x)
            params = jax.tree_util.tree_map(jnp.zeros_like, params)
            for expert in range(5):
                params['params'][f'expert_{expert}']['Dense_1']['bias'] = jnp.full((32,), float(expert))
            result = np.asarray(model.apply(params, x))
            expected = np.full((5, 32), 2.) if kind == 'moe' else np.repeat(np.arange(5)[:, None], 32, axis=1)
            np.testing.assert_allclose(result, expected, atol=1e-10)

    def test_smoothing_and_sampling_keep_units(self):
        angles = np.deg2rad([-.7, 0., .7, 2.])
        labels = np.repeat(np.array([0., 1., 5., 10.])[:, None], 32, axis=1)
        np.testing.assert_allclose(smooth_labels(angles, labels)[:, 0], [.5, 2., 3., 10.])
        np.testing.assert_allclose(sampling_weights([1, 3], 0, 3), [.25, .75])
        np.testing.assert_allclose(sampling_weights([1, 3], 2, 3), [.5, .5])
        np.testing.assert_allclose(sampling_weights([0, 0], 0, 3), [.5, .5])

    def test_physical_gradient_reaches_network(self):
        model = PulseNetwork((4,), 'moe', 2)
        x = jnp.array([[.2]])
        params = model.init(jax.random.PRNGKey(1), x)
        loss, _ = physical_functions(Config(segments=16))
        def objective(p):
            return loss(model.apply(p, x)[0], .2*np.pi)
        gradient = jax.grad(objective)(params)
        leaves = jax.tree_util.tree_leaves(gradient)
        self.assertTrue(all(np.isfinite(a).all() for a in leaves))
        self.assertGreater(sum(float(jnp.sum(jnp.abs(a))) for a in leaves), 1e-6)
        # Directional derivative checks the whole mixture and propagator path.
        direction = jax.tree_util.tree_map(lambda a: jnp.ones_like(a)*.1, params)
        eps = 1e-3
        plus = jax.tree_util.tree_map(lambda a, b: a+eps*b, params, direction)
        minus = jax.tree_util.tree_map(lambda a, b: a-eps*b, params, direction)
        finite = float(objective(plus)-objective(minus))/(2*eps)
        exact = sum(float(jnp.sum(a*b)) for a,b in zip(leaves, jax.tree_util.tree_leaves(direction)))
        self.assertAlmostEqual(exact, finite, delta=3e-5)

    def test_published_sample_count_and_endpoint_convention(self):
        angles = (np.arange(10000)+.5)*2*np.pi/10000-np.pi
        labels = np.repeat(np.arange(10000.)[:, None], 2, axis=1)
        actual = smooth_labels(angles, labels, sample_count=50)
        for i in (0, 25, 5000, 9975, 9999):
            expected = labels[max(0, i-25):min(10000, i+25)].mean(axis=0)
            np.testing.assert_allclose(actual[i], expected)
        # An impulse distinguishes exactly 50 samples from 51 inclusive angles.
        labels[:] = 0
        labels[5000] = 1
        self.assertEqual(smooth_labels(angles, labels, sample_count=50)[5000, 0], 1/50)

    def test_saved_optimizer_and_rng_continue_identically(self):
        optimizer = optax.adam(1e-3)
        params = {'x': jnp.array([1., 2.])}
        state = optimizer.init(params)
        updates, state = optimizer.update({'x': params['x']**2}, state, params)
        params = optax.apply_updates(params, updates)
        rng = np.random.default_rng(12)
        rng.normal(size=5)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'checkpoint.pkl'
            atomic_pickle(path, dict(params=params, optimizer_state=state, rng=rng.bit_generator.state))
            with path.open('rb') as f:
                restored = pickle.load(f)
        next_rng = np.random.default_rng()
        next_rng.bit_generator.state = restored['rng']
        np.testing.assert_array_equal(rng.normal(size=5), next_rng.normal(size=5))
        a, sa = optimizer.update({'x': params['x']**2}, state, params)
        p = restored['params']
        b, sb = optimizer.update({'x': p['x']**2}, restored['optimizer_state'], p)
        for left, right in zip(jax.tree_util.tree_leaves((a, sa)), jax.tree_util.tree_leaves((b, sb))):
            np.testing.assert_array_equal(left, right)


if __name__ == '__main__':
    unittest.main()
