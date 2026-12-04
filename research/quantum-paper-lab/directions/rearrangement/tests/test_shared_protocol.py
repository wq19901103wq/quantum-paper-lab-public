"""公共初态与评估协议回归；独立循环核对完成、超时和随机动作序列。"""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from paper_1d import evaluate_episode, seeded_inputs
from ppo_environment import Rearrangement1D


class SharedProtocolTests(unittest.TestCase):
    def test_seeds_preserve_original_inputs_and_global_rng(self):
        np.random.seed(812)
        before = np.random.get_state()
        inputs = seeded_inputs(50, 8, first_seed=9100)
        after = np.random.get_state()
        self.assertEqual(before[0], after[0])
        np.testing.assert_array_equal(before[1], after[1])
        self.assertEqual(before[2:], after[2:])
        for seed, state in inputs:
            expected = (np.random.default_rng(seed).random(50) < .6).astype(np.int8)
            np.testing.assert_array_equal(state, expected)
            self.assertEqual(state.dtype, np.int8)
        self.assertEqual(len(seeded_inputs(20, 3, loading_probability=0)), 3)
        self.assertFalse(seeded_inputs(20, 1, loading_probability=0)[0][1].any())
        self.assertTrue(seeded_inputs(20, 1, loading_probability=1)[0][1].all())
        self.assertEqual(seeded_inputs(20, 0), [])

    def test_evaluation_matches_independent_original_loop(self):
        full = np.zeros(20, dtype=np.int8)
        full[6:14] = 1
        one_move = full.copy()
        one_move[6], one_move[5] = 0, 1
        cases = [(full, lambda _: 0), (one_move, lambda _: 5),
                 (np.zeros(20, dtype=np.int8), lambda _: 0)]
        # Seed each random policy separately so both evaluators see identical actions.
        for _, occupancy in seeded_inputs(20, 4):
            cases.append((occupancy, None))
        for occupancy, policy in cases:
            env = Rearrangement1D(sites=20, max_steps=37)
            obs, info = env.reset(options={'occupancy': occupancy})
            end, limit, steps, moves, reward_sum = info['success'], False, 0, 0, 0.
            rng = np.random.default_rng(17)
            while not (end or limit):
                action = policy(obs) if policy else rng.integers(20)
                obs, reward, end, limit, info = env.step(int(action))
                steps += 1
                moves += int(info['moved'])
                reward_sum += reward
            rng = np.random.default_rng(17)
            actual = evaluate_episode(occupancy, policy or (lambda _: rng.integers(20)),
                                      max_steps=37)
            self.assertEqual((actual['steps'], actual['valid_moves'], actual['success'],
                              actual['truncated']), (steps, moves, end, limit))
            self.assertEqual(actual['reward'], reward_sum)
            self.assertEqual(actual['final'], env.state.astype(int).tolist())


if __name__ == '__main__':
    unittest.main()
