import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from qudit_snap_pareto import frontier


class QuditSnapParetoTests(unittest.TestCase):
    def test_frontier_and_archived_search(self):
        records = [
            {'index': 0, 'parameters': 100, 'dev_mse': 0.5},
            {'index': 1, 'parameters': 200, 'dev_mse': 0.6},
            {'index': 2, 'parameters': 200, 'dev_mse': 0.4},
            {'index': 3, 'parameters': 300, 'dev_mse': 0.45},
        ]
        self.assertEqual([r['index'] for r in frontier(records)], [0, 2])
        metrics = Path(__file__).resolve().parents[1] / 'results' / 'qudit-snap-search100-20261216' / 'summary.json'
        if metrics.exists():
            import json
            d = json.loads(metrics.read_text())
            self.assertEqual(d['configuration_count'], 100)
            self.assertGreaterEqual(d['pareto_count'], 11)


if __name__ == '__main__':
    unittest.main()
