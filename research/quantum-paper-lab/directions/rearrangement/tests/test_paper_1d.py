"""Independent state-graph checks of the SciPy scheduling adapter and evaluator."""
from collections import deque
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from paper_1d import assignment_plan, evaluate_episode


class PaperTaskTests(unittest.TestCase):
    def test_matching_and_scheduler_against_exhaustive_state_graph(self):
        # Reverse BFS gives the true minimum cost for every possible 10-site state,
        # including enough-total-atoms but directionally unreachable inputs.
        n = 10
        reverse = [[] for _ in range(1 << n)]
        distance = {}
        queue = deque()
        for state in range(1 << n):
            if all(state & (1 << i) for i in range(3, 7)):
                distance[state] = 0
                queue.append(state)
            for source in range(n):
                dest = source+(1 if source < n//2 else -1)
                if state & (1 << source) and not state & (1 << dest):
                    after = state ^ (1 << source) ^ (1 << dest)
                    reverse[after].append(state)
        while queue:
            after = queue.popleft()
            for before in reverse[after]:
                if before not in distance:
                    distance[before] = distance[after]+1
                    queue.append(before)
        for bits in range(1 << n):
            state = np.array([(bits >> i) & 1 for i in range(n)], dtype=np.int8)
            plan = assignment_plan(state)
            self.assertEqual(plan['cost'], distance.get(bits), bits)
            for source in plan['actions']:
                dest = source+(1 if source < n//2 else -1)
                self.assertEqual((state[source], state[dest]), (1, 0))
                state[source], state[dest] = 0, 1
            if plan['cost'] is not None:
                self.assertTrue(state[3:7].all())

    def test_deterministic_cycle_matches_full_rollout(self):
        for limit in (19, 20):
            for cycle in (False, True):
                state = np.zeros(20, dtype=np.int8)
                state[9] = 1
                policy = (lambda obs: 9 if obs[0, 9] else 10) if cycle else (lambda obs: 0)
                fast = evaluate_episode(state, policy, max_steps=limit, deterministic=True)
                slow = evaluate_episode(state, policy, max_steps=limit, deterministic=False)
                for field in ('success', 'truncated', 'steps', 'valid_moves', 'final'):
                    self.assertEqual(fast[field], slow[field])
                self.assertAlmostEqual(fast['reward'], slow['reward'])
                self.assertGreater(fast['skipped_cycle_steps'], 0)

    def test_already_full_and_one_move(self):
        state = np.zeros(20, dtype=np.int8); state[6:14] = 1
        full = evaluate_episode(state, lambda _: 0, deterministic=True)
        self.assertEqual(full['steps'], 0)
        self.assertTrue(full['success'])
        state[6], state[5] = 0, 1
        one = evaluate_episode(state, lambda _: 5, deterministic=True)
        self.assertEqual((one['steps'], one['valid_moves'], one['success']), (1, 1, True))


if __name__ == '__main__':
    unittest.main()
