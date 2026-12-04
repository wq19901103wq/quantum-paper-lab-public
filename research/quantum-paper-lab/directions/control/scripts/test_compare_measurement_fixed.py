"""Check fixed-feedback parameter mapping and compatibility with PPO test streams."""
import jax
import jax.numpy as jnp
import numpy as np

from compare_measurement_fixed import fixed_action, fixed_rollout
from measurement_feedback import Config, FeedbackModel, bhm_operators
from measurement_fixed_feedback import analytic_reference
from measurement_ppo import PPO, PPOConfig


def test_record_multiplier_order_and_executed_bounds():
    theta = jnp.array([1., 2., 3., 4., .5, -2.])
    obs = jnp.array([[0., 0., 0., 0., 4.], [0., 0., 0., 0., -3.]])
    action, raw = fixed_action(theta, obs, True)
    np.testing.assert_allclose(raw, [[2., -8., 1., 2., 3., 4.], [-1.5, 6., 1., 2., 3., 4.]])
    np.testing.assert_allclose(action, [[2., -5., 1., 2., 3., 4.], [-1.5, 5., 1., 2., 3., 4.]])
    np.testing.assert_array_equal(fixed_action(theta, obs, False)[0], raw)


def test_paper_zero_mode_and_ppo_random_streams():
    basis, _, h, _, feedback = bhm_operators(interaction=0.)
    _, vectors = np.linalg.eigh(h)
    analytic = analytic_reference(basis, feedback, vectors[:, 0], .3, 0.)
    theta = np.array(analytic['theta'])
    assert sum(abs(np.array(analytic['eigenvalues'])) < 1e-10) == 2
    assert sum(abs(np.array(analytic['real_coefficient_eigenvalues'])) < 1e-10) == 1
    jump = np.sqrt(.3) * np.diag(basis @ theta[:4]) - 1j * np.einsum('a,aij->ij', theta[4:], feedback)
    assert abs(theta[4]) < 1e-12
    assert np.linalg.norm(jump @ vectors[:, 0]) < 1e-12
    np.testing.assert_allclose(np.linalg.norm(theta), 1.)

    model = FeedbackModel(Config(task='bhm', interaction=0., gamma_time=.18))
    trainer = PPO(model, PPOConfig(envs=8, minibatches=2))
    state = trainer.initialize(jax.random.PRNGKey(1))
    key = jax.random.PRNGKey(100042)
    _, expected = trainer.rollout(state.params, key, 8, zero=True)
    actual = fixed_rollout(model, jnp.zeros(6), key, 8)
    for name in ('energy', 'fidelity', 'control', 'reward', 'obs'):
        np.testing.assert_allclose(actual[name], expected[name], rtol=0, atol=2e-6)
    controlled = fixed_rollout(model, jnp.asarray(theta), key, 8)
    np.testing.assert_array_equal(controlled['initial_fock_indices'], actual['initial_fock_indices'])
    np.testing.assert_array_equal(controlled['obs'][0], actual['obs'][0])
    np.testing.assert_allclose(controlled['obs'][1:, :, :4],
                               np.broadcast_to(theta[:4], (2, 8, 4)), atol=1e-7)
