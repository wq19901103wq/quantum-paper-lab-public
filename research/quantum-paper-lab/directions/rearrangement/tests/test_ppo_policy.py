"""Check geometric skipping, valid movement, and comparison denominators."""
from pathlib import Path
import sys
import unittest

import numpy as np
import torch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ppo_policy import draw, sample, summarize


class TestPolicy(unittest.TestCase):
    def test_geometric_wait_and_conditional_choice(self):
        p = np.array([[.5, .125, .375]]*5)
        legal = np.array([[False, True, True]]*5)
        t, a = draw(p, legal, np.array([0., .49, .501, .8, .99]),
                    np.array([0., .25, .24, .9, .99]), 3)
        np.testing.assert_array_equal(t, [1, 1, 2, 3, 4])
        np.testing.assert_array_equal(a, [1, 2, 1, 2, 2])

    def test_terminal_on_last_move_and_timeout(self):
        states = np.zeros((3, 50), dtype=np.int8)
        states[0, 14:35] = 1
        states[0, 15] = 0
        states[1, 15:35] = 1

        def only_14(obs):
            logits = torch.full((len(obs), 50), -torch.inf)
            logits[:, 14] = 0.
            return logits

        won, steps, moves = sample(states, only_14, limit=1)
        np.testing.assert_array_equal(won, [True, True, False])
        np.testing.assert_array_equal(steps, [1, 0, 1])
        np.testing.assert_array_equal(moves, [1, 0, 0])

    def test_only_joint_successes_are_paired(self):
        a = (np.array([True, True, False]), np.array([8, 8, 10]), np.array([3, 5, 6]))
        b = (np.array([True, False, True]), a[1], np.array([7, 0, 4]))
        stats = summarize(a, b, np.array([2., 3., 3.]), dict(ppo_mean=72, ppo_std=26))
        self.assertEqual(stats["matched"], 1)
        self.assertEqual(stats["moves_success"]["mean"], 4)
        self.assertEqual(stats["paired_moves_minus_uniform"]["mean"], -4)
        with self.assertRaises(ValueError):
            summarize(a, b, np.array([4., 3., 3.]), {})


if __name__ == "__main__":
    unittest.main()
