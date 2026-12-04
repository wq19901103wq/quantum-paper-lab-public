"""Independent small physics checks and recurrent/resume checks."""
import unittest
from dataclasses import replace

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np
from scipy.linalg import expm

from measurement_feedback import Config, FeedbackModel, model_arrays
from measurement_ppo import PPO, PPOConfig, generalized_advantage, log_probability


class MeasurementTests(unittest.TestCase):
    def test_unitaries_against_scipy(self):
        rng = np.random.default_rng(96)
        for task in ("ghz4", "ghz22", "bhm"):
            config = Config(task=task)
            model, raw = FeedbackModel(config), model_arrays(config)
            psi = rng.normal(size=(3, len(raw["target"]))) + 1j*rng.normal(size=(3, len(raw["target"])))
            psi /= np.linalg.norm(psi, axis=1)[:, None]
            beta = rng.normal(size=(3, model.beta_dim))
            actual = np.asarray(model.unitary(jnp.asarray(psi), jnp.asarray(beta)))
            expected = np.stack([expm(-1j*config.dt*(raw["drift"] + np.einsum("i,ijk->jk", b, raw["feedback"]))) @ p
                                 for p, b in zip(psi, beta)])
            np.testing.assert_allclose(actual, expected, atol=2e-6)
            np.testing.assert_allclose(np.linalg.norm(actual, axis=1), 1, atol=2e-6)

    def test_measurement_kraus_from_returned_record(self):
        model = FeedbackModel(Config())
        psi = jnp.ones((4, 16), dtype=jnp.complex64) / 4
        alpha = jax.random.normal(jax.random.PRNGKey(8), (4, 4))
        actual, obs = model.measure(psi, alpha, jax.random.PRNGKey(9))
        c = np.asarray(alpha @ model.arrays["measurements"])
        exponent = -2*.3*.2*(c-np.asarray(obs)[:, -1, None])**2
        expected = np.asarray(psi) * np.exp(exponent-exponent.max(1)[:, None])
        expected /= np.linalg.norm(expected, axis=1)[:, None]
        np.testing.assert_allclose(actual, expected, atol=2e-6)

    def test_reward_mean_and_target(self):
        for task in ("ghz4", "ghz22", "bhm"):
            model = FeedbackModel(Config(task=task))
            n = len(model.arrays["target"])
            psi = np.arange(1, n+1) + 1j*np.arange(n, 0, -1)
            psi /= np.linalg.norm(psi)
            a = {k: np.asarray(v) for k, v in model.arrays.items()}
            probabilities = abs(np.einsum("gji,j->gi", a["group_vectors"].conj(), psi))**2
            expected_reward = -np.sum(probabilities*(a["group_values"]-a["group_centers"][:, None]))
            energy = np.vdot(psi, a["objective"] @ psi).real
            self.assertAlmostEqual(expected_reward, a["ground_energy"]-energy, places=5)
            samples = np.asarray(model.terminal_reward(jnp.tile(jnp.asarray(psi), (40000, 1)), jax.random.PRNGKey(11)))
            self.assertLess(abs(samples.mean()-expected_reward), 5*samples.std()/np.sqrt(len(samples)))
            if task != "bhm":
                target_rewards = model.terminal_reward(jnp.tile(model.arrays["target"], (1000, 1)), jax.random.PRNGKey(5))
                np.testing.assert_allclose(target_rewards, 0, atol=1e-5)

    def test_exact_born_ensemble_channel(self):
        # An independent unconditional-channel identity: diagonal populations
        # stay fixed and rho_ij decays by exp(-gamma*dt*(c_i-c_j)^2).
        # This catches sampling only around <c>, even when each conditional
        # state correctly uses the returned record in a Kraus update.
        model = FeedbackModel(Config(measurement_rule="born_exact"))
        count = 80000
        psi = np.zeros(16, np.complex64)
        psi[0], psi[-1] = np.sqrt(.9), np.sqrt(.1)*np.exp(.6j)
        for alpha in ([1., .3, -.2, .1], [5., 5., 5., 5.]):
            updated, obs = jax.jit(model.measure)(
                jnp.tile(psi, (count, 1)), jnp.tile(jnp.array(alpha), (count, 1)),
                jax.random.PRNGKey(19))
            updated, record = np.asarray(updated), np.asarray(obs)[:, -1].astype(float)
            c = np.asarray(alpha) @ np.asarray(model.arrays["measurements"])
            population = abs(updated[:, 0].astype(complex))**2
            self.assertLess(abs(population.mean()-.9), 5*population.std()/np.sqrt(count)+2e-6)
            coherence = updated[:, 0].astype(complex)*updated[:, -1].conj()
            expected = psi[0]*psi[-1].conj()*np.exp(-.3*.2*(c[0]-c[-1])**2)
            for samples, target in ((coherence.real, expected.real), (coherence.imag, expected.imag)):
                self.assertLess(abs(samples.mean()-target), 5*samples.std()/np.sqrt(count)+2e-6)
            mean = .9*c[0]+.1*c[-1]
            variance = .9*(c[0]-mean)**2+.1*(c[-1]-mean)**2+1/(8*.3*.2)
            self.assertLess(abs(record.mean()-mean), 5*np.sqrt(variance/count))
            centered_square = (record-mean)**2
            self.assertLess(abs(centered_square.mean()-variance),
                            5*centered_square.std()/np.sqrt(count))
            np.testing.assert_allclose(np.linalg.norm(updated, axis=1), 1, atol=2e-6)

    def test_exact_born_preserves_degenerate_superposition(self):
        model = FeedbackModel(Config(measurement_rule="born_exact"))
        psi = jnp.zeros((16,), jnp.complex64).at[0].set(1/np.sqrt(2)).at[-1].set(1j/np.sqrt(2))
        # c=Z1-Z2 is zero on both supported states. Sampling an internal
        # mixture index must not collapse this coherent superposition.
        states = jnp.tile(psi, (64, 1))
        updated, _ = model.measure(states, jnp.tile(jnp.array([5., -5., 0., 0.]), (64, 1)),
                                   jax.random.PRNGKey(20))
        np.testing.assert_allclose(updated, states, atol=2e-6)

    def test_bhm_ground_energy_and_hopping(self):
        # Four open sites: noninteracting bosons occupy the single-particle
        # ground orbital with energy -2*cos(pi/(L+1)), four particles total.
        raw = model_arrays(Config(task="bhm", interaction=0))
        self.assertAlmostEqual(raw["ground_energy"], -8*np.cos(np.pi/5), places=10)
        for matrix in (raw["drift"], *raw["feedback"]):
            np.testing.assert_allclose(matrix, matrix.conj().T)

    def test_terminal_gae(self):
        config = PPOConfig(discount=.9, gae_lambda=1.)
        advantage, target = generalized_advantage(jnp.array([[0.], [0.], [2.]]), jnp.array([[.1], [.2], [.3]]), config)
        np.testing.assert_allclose(target[:, 0], [1.62, 1.8, 2.], atol=1e-6)

    def test_sequence_and_resume(self):
        model = FeedbackModel(Config(gamma_time=.12))
        trainer = PPO(model, PPOConfig(envs=4, updates=4, epochs=1, minibatches=2))
        state = trainer.initialize(jax.random.PRNGKey(1))
        hidden = jnp.zeros((4, 128))
        obs = jax.random.normal(jax.random.PRNGKey(2), (3, 4, 5))
        sequence = trainer.network.apply(state.params, hidden, obs)
        chunks = []
        for t in range(3):
            hidden, mean, log_std, value = trainer.network.apply(state.params, hidden, obs[t:t+1])
            chunks.append(mean)
        np.testing.assert_allclose(sequence[1], jnp.concatenate(chunks), atol=1e-6)
        state, key, stats = trainer.update(state, jax.random.PRNGKey(3))
        saved = serialization.to_bytes(dict(state=state, key=key))
        restored = serialization.from_bytes(dict(state=state, key=key), saved)
        left = trainer.update(state, key)
        right = trainer.update(restored["state"], restored["key"])
        for a, b in zip(jax.tree_util.tree_leaves(left), jax.tree_util.tree_leaves(right)):
            np.testing.assert_array_equal(a, b)
        self.assertTrue(np.isfinite(np.asarray(left[-1]["losses"])).all())

    def test_feedback_floor_distribution_and_likelihood(self):
        model = FeedbackModel(Config(gamma_time=.12, measurement_rule="born_exact"))
        config = PPOConfig(envs=4, updates=4, epochs=1, minibatches=2)
        base, floor = PPO(model, config), PPO(model, replace(config, feedback_std_floor=.3))
        state = base.initialize(jax.random.PRNGKey(1))
        # Force a collapsed Gaussian on all channels, then verify that only
        # beta is raised. No new parameters or changed checkpoint layout.
        params = jax.tree_util.tree_map(lambda x: x, state.params)
        params["params"]["Dense_4"]["kernel"] = jnp.zeros_like(params["params"]["Dense_4"]["kernel"])
        params["params"]["Dense_4"]["bias"] = jnp.full((8,), -3.)
        hidden, obs = jnp.zeros((4, 128)), jnp.zeros((1, 4, model.obs_dim))
        original = base.network.apply(params, hidden, obs)
        raised = floor.network.apply(params, hidden, obs)
        np.testing.assert_array_equal(original[1], raised[1])
        np.testing.assert_array_equal(original[3], raised[3])
        np.testing.assert_allclose(jnp.exp(raised[2][..., :4]), .3, atol=1e-7)
        np.testing.assert_array_equal(original[2][..., 4:], raised[2][..., 4:])
        _, trajectory = floor.rollout(params, jax.random.PRNGKey(2), 4)
        _, mean, log_std, _ = floor.network.apply(params, hidden, trajectory["obs"])
        # Sequence replay is also the likelihood used during PPO updates.
        expected = log_probability(trajectory["action"], mean, log_std, config.action_rule)
        np.testing.assert_allclose(expected, trajectory["logp"], atol=2e-6)
        updated, _, stats = floor.update(state.replace(params=params), jax.random.PRNGKey(3))
        self.assertTrue(all(np.isfinite(x).all() for x in jax.tree_util.tree_leaves(updated.params)))
        self.assertTrue(np.isfinite(np.asarray(stats["losses"])).all())


if __name__ == "__main__":
    unittest.main()
