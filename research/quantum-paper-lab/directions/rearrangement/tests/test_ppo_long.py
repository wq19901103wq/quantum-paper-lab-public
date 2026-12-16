import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ppo_long import summarize_run


class PPOLongTests(unittest.TestCase):
    def test_archived_continuation(self):
        metrics = Path(__file__).resolve().parents[1] / 'results' / 'ppo-long-20261216' / 'metrics.json'
        rows, _ = summarize_run(metrics)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['total_timesteps'] == 139264 for r in rows))
        self.assertTrue(all(r['deterministic_successes'] == 0 for r in rows))
        self.assertEqual({r['branch'] for r in rows},
                         {'sb3_default', 'one_step_critic', 'argmax_collection', 'argmax_one_step'})


if __name__ == '__main__':
    unittest.main()
