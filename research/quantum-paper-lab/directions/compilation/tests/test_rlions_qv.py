"""QV checks on four-port transfers, dependency ordering, and archived ablations."""
from collections import deque
import gzip
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import rlions_qv as qv
sys.path.pop(0)


class TestQV(unittest.TestCase):
    def test_rotate_empty_and_loaded(self):
        drum = deque([3, 1, None])
        self.assertEqual(qv.q_transfer([], drum, [], 1, 7), 1)
        self.assertEqual(list(drum), [None, 3, 1])
        self.assertEqual(qv.q_transfer([], drum, [], 1, 7), 4)
        self.assertEqual(list(drum), [1, None, 3])
        self.assertEqual(qv.q_transfer([], drum, [], 1, 4), 4)
        self.assertEqual(list(drum), [None, 3, 1])

    def test_insert_and_unload(self):
        drum, compute = deque([None, 1, None]), [5]
        qv.q_transfer([], drum, compute, 1, 10)
        self.assertEqual(list(drum), [5, None, 1])
        qv.q_transfer([], drum, compute, 1, 5)
        self.assertEqual(compute, [5])
        qv.q_transfer([], drum, compute, 1, 11)
        self.assertEqual(list(drum), [1, None, 5])
        qv.q_transfer([], drum, compute, 1, 8)
        self.assertEqual(compute, [5])

    def test_reject_invalid(self):
        for s, d, c, action in [([], [None, 1], [], 5), ([1], [2, 3], [], 0),
                                ([1], [None, 2], [], 6), ([], [1, 2], [], 12)]:
            with self.assertRaises(ValueError):
                qv.q_transfer(s, deque(d), c, 1, action)
        spam = [1]
        qv.q_transfer(spam, deque([None, 2]), [], 3, 6)
        self.assertEqual(spam, [1, 2])

    def test_independent_first_completion(self):
        case = dict(ions=3, circuit=[[0, 1]], ops=1, stacks=[[], [], [0, 1, 2], []])
        self.assertEqual(qv.q_duration(case, 1, [5, 5]), 2)
        with self.assertRaisesRegex(ValueError, 'trailing'):
            qv.q_duration(case, 1, [5, 5, 10])
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            qv.q_duration(case, 1, [5])

    def test_real_time_and_mismatch(self):
        with gzip.open(qv.INPUT, 'rt') as f:
            next(f)
            case = json.loads(next(f))
        values = qv.durations(case)
        self.assertEqual(values['q'], 49.75)
        self.assertEqual(values['q3'], 47.25)
        self.assertEqual(values['x'], 46)
        self.assertNotIn('basic', values)
        case['runs']['q'][0] = 50
        with self.assertRaises(ValueError):
            qv.durations(case)

    def test_all_groups(self):
        metrics, rows = qv.analyze(qv.INPUT)
        self.assertEqual(metrics['totals']['solved'], 6024)
        self.assertEqual(metrics['totals']['unsolved'], 2376)
        self.assertEqual(len(rows), 84)
        self.assertTrue(all(r['passed'] for r in rows))
        self.assertEqual([metrics['table_III'][k]['local'] for k in qv.TABLE], [50, 50, 26, 26, 0])
        self.assertTrue(all(e['passed'] for e in metrics['improvement_percent'].values()))
