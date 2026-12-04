"""Architecture choices must not change when test outcomes change."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from qudit_snap_search_finetune import select_records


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


if __name__ == '__main__':
    unittest.main()
