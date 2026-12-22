"""Check TD boundaries, literal argmax collection, and checkpoint continuity."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
import gymnasium as gym
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.buffers import RolloutBuffer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from ppo_environment import PaperCNN, Rearrangement1D
from ppo_method import CollectionPolicy, OneStepCriticBuffer, load_branch, mode_diagnostic, state_digest


class BoundaryEnv(gym.Env):
    observation_space = gym.spaces.Box(0., 100., shape=(1,), dtype=np.float32)
    action_space = gym.spaces.Discrete(2)

    def __init__(self, timeout):
        self.timeout = timeout

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        return np.array([50.], dtype=np.float32), {}

    def step(self, action):
        return np.array([7.], dtype=np.float32), 1., not self.timeout, self.timeout, {}


class MethodTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.checkpoint = ROOT/'results/ppo-comparison-20261027/ppo_continued.zip'
        if not cls.checkpoint.exists():
            # The public checkout omits old training archives. Exercise the same
            # CNN and a populated Adam state without using this fixture for scoring.
            tmp = tempfile.TemporaryDirectory()
            cls.addClassCleanup(tmp.cleanup)
            cls.checkpoint = Path(tmp.name)/'fixture.zip'
            model = PPO('MlpPolicy', Rearrangement1D(), seed=1701, device='cpu',
                        n_steps=32, batch_size=32, n_epochs=1,
                        policy_kwargs=dict(features_extractor_class=PaperCNN,
                                           share_features_extractor=False,
                                           net_arch=dict(pi=[128], vf=[128]),
                                           activation_fn=torch.nn.ReLU))
            model.learn(total_timesteps=32)
            model.save(cls.checkpoint)
            model.env.close()

    def test_one_step_target_preserves_actor_gae_and_reset_boundaries(self):
        buffer = OneStepCriticBuffer(3, gym.spaces.Box(0., 1., shape=(1,)), gym.spaces.Discrete(2),
                                    gamma=.9, gae_lambda=.8, n_envs=2)
        buffer.values[:] = [[2, 3], [4, 5], [6, 7]]
        buffer.rewards[:] = [[1, 2], [3, 4], [5, 6]]
        buffer.episode_starts[:] = [[1, 1], [0, 1], [1, 0]]
        reference = copy.deepcopy(buffer)
        # Explicitly call the upstream method for the GAE reference.
        RolloutBuffer.compute_returns_and_advantage(reference, torch.tensor([8., 9.]), np.array([False, True]))
        buffer.compute_returns_and_advantage(torch.tensor([8., 9.]), np.array([False, True]))
        np.testing.assert_allclose(buffer.returns, [[4.6, 2.], [3., 10.3], [12.2, 6.]])
        np.testing.assert_array_equal(buffer.advantages, reference.advantages)
        self.assertFalse(np.allclose(buffer.returns, reference.returns))

    def test_sb3_collector_bootstraps_timeouts_exactly_once(self):
        for timeout in (False, True):
            model = PPO(CollectionPolicy, BoundaryEnv(timeout), n_steps=2, batch_size=2,
                        gamma=.9, gae_lambda=.8, rollout_buffer_class=OneStepCriticBuffer,
                        policy_kwargs={'net_arch': []}, seed=1)
            with torch.no_grad():
                for parameter in model.policy.parameters():
                    parameter.zero_()
                model.policy.value_net.bias.fill_(3.)
            _, callback = model._setup_learn(2)
            model.collect_rollouts(model.env, callback, model.rollout_buffer, 2)
            np.testing.assert_allclose(model.rollout_buffer.returns, 3.7 if timeout else 1.)
            np.testing.assert_allclose(model.rollout_buffer.advantages, .7 if timeout else -2., atol=1e-6)
            model.env.close()

    def test_branches_restore_identical_weights_and_adam(self):
        checkpoint = self.checkpoint
        original = PPO.load(checkpoint, device='cpu')
        self.assertTrue(original.policy.optimizer.state)
        for argmax in (False, True):
            for one_step in (False, True):
                branch = load_branch(checkpoint, Rearrangement1D(), argmax_collection=argmax,
                                     one_step_critic=one_step)
                self.assertEqual(state_digest(original.get_parameters()), state_digest(branch.get_parameters()))
                self.assertEqual(branch.num_timesteps, original.num_timesteps)
                self.assertEqual(branch.policy.argmax_collection, argmax)
                self.assertEqual(isinstance(branch.rollout_buffer, OneStepCriticBuffer), one_step)
                branch.env.close()

    def test_collection_predict_save_reload_and_nonmutating_probe(self):
        model = load_branch(self.checkpoint, Rearrangement1D(),
                            argmax_collection=True, one_step_critic=True)
        obs, _ = Rearrangement1D().reset(seed=42)
        obs = np.repeat(obs[None], 128, axis=0)
        model.policy.set_training_mode(False)
        with torch.no_grad():
            actions, _, _ = model.policy(torch.tensor(obs))
        expected, _ = model.predict(obs, deterministic=True)
        np.testing.assert_array_equal(actions.numpy(), expected)
        torch.manual_seed(42)
        sampled, _ = model.predict(obs, deterministic=False)
        self.assertGreater(len(set(sampled)), 1)
        _, callback = model._setup_learn(32, reset_num_timesteps=False)
        model.collect_rollouts(model.env, callback, model.rollout_buffer, 32)
        before = state_digest(model.get_parameters())
        probe = mode_diagnostic(model)
        self.assertEqual(before, state_digest(model.get_parameters()))
        self.assertTrue(probe['policy_state_restored'])
        self.assertLess(probe['eval_vs_collection_logprob_max_abs'], 1e-5)
        model.train()
        with tempfile.TemporaryDirectory() as temporary:
            checkpoint = Path(temporary)/'model.zip'
            model.save(checkpoint)
            loaded = PPO.load(checkpoint, device='cpu')
            self.assertTrue(loaded.policy.argmax_collection)
            self.assertIsInstance(loaded.rollout_buffer, OneStepCriticBuffer)
            self.assertEqual(state_digest(model.get_parameters()), state_digest(loaded.get_parameters()))
        model.env.close()


if __name__ == '__main__':
    unittest.main()
