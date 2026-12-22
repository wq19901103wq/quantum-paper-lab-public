"""Frozen feedback checks for the JAX environment."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import jax
import jax.numpy as jnp
import numpy as np
from ghz_policy import Config, FeedbackModel, Intervention, paired, replay


class Echo:
    def apply(self, params, hidden, observations):
        return hidden, observations


class TestPolicy(unittest.TestCase):
    def test_intervention_does_not_replace_measurement_coefficients(self):
        obs = jnp.arange(10.).reshape(1, 2, 5)
        hidden = jnp.ones((2, 128))
        for mode in ("reset", "blind", "reset_blind"):
            h, x = Intervention(Echo(), mode).apply(None, hidden, obs)
            np.testing.assert_array_equal(x[..., :4], obs[..., :4])
            np.testing.assert_array_equal(x[..., 4], 0 if "blind" in mode else obs[..., 4])
            np.testing.assert_array_equal(h, 0 if "reset" in mode else hidden)

    def test_zero_action_is_initial_state(self):
        model = FeedbackModel(Config(gamma_time=.6, measurement_rule="born_exact"))
        traces = replay(model, jax.random.PRNGKey(7), jnp.zeros((10, 8, 8)))
        np.testing.assert_allclose(traces["fidelity"], .5, atol=2e-6)
        np.testing.assert_allclose(traces["energy"], -3., atol=2e-6)

    def test_swaps_are_clustered(self):
        r = paired([0, 1, .1, .9], [.5]*4, swapped=True)
        self.assertEqual(r["independent_units"], 2)
        np.testing.assert_allclose(r["ci95"], 0., atol=1e-14)
        with self.assertRaises(ValueError):
            paired([1, 0, 0], [0]*3, swapped=True)


if __name__ == "__main__":
    unittest.main()
