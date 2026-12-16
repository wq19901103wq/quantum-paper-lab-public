"""Architecture choices must not change when test outcomes change."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from qudit_snap_search_finetune import pareto_frontier, select_pareto_records, select_records


class SelectionTest(unittest.TestCase):
    def test_test_metrics_cannot_select_architecture(self):
        records = [dict(index=0, dev_mse=.2, test={'mean': 0.}),
                   dict(index=1, dev_mse=.1, test={'mean': 1.}),
                   dict(index=2, dev_mse=.3, test={'mean': .5})]
        changed = copy.deepcopy(records)
        for record in changed:
            record['test'] = {'squared_trace_infidelity': {'mean': 1. - record['test']['mean']}}
        self.assertEqual([r['index'] for r in select_records(records, 2)], [1, 0])
        self.assertEqual([r['index'] for r in select_records(changed, 2)], [1, 0])
        self.assertEqual([r['index'] for r in records], [0, 1, 2])

    def test_pareto_selection_ignores_test_metrics(self):
        records = [dict(index=0, parameters=100, dev_mse=.5, test={'mean': 0.}),
                   dict(index=1, parameters=200, dev_mse=.4, test={'mean': 0.}),
                   dict(index=2, parameters=300, dev_mse=.45, test={'mean': 0.}),
                   dict(index=3, parameters=400, dev_mse=.3, test={'mean': 0.}),
                   dict(index=4, parameters=500, dev_mse=.2, test={'mean': 0.})]
        self.assertEqual([r['index'] for r in pareto_frontier(records)], [0, 1, 3, 4])
        picked = select_pareto_records(records, 3)
        self.assertEqual([r['index'] for r in picked], [0, 3, 4])
        for r in records:
            r['test'] = {'mean': 1. - r['dev_mse']}
        self.assertEqual([r['index'] for r in select_pareto_records(records, 3)], [0, 3, 4])


if __name__ == '__main__':
    unittest.main()
