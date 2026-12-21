"""Keep shuttling quality separate from search-time guarantees."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import rlions_budget as budget
sys.path.pop(0)


class TestSearchBudget(unittest.TestCase):
    def test_figure4_endpoints_and_deadlines(self):
        groups = list(budget.by_size(budget.load_cases()))
        self.assertEqual(sum(g['shorter'] for g in groups), 1200)
        self.assertEqual(sum(g['configured_within'] for g in groups), 365)
        self.assertEqual(sum(g['finished_within'] for g in groups), 24)
        self.assertEqual(groups[-1]['configured_within'], 2)
        self.assertEqual(groups[-1]['finished_within'], 0)
        self.assertAlmostEqual(groups[0]['saved_pct'], 16.197303, places=6)
        self.assertAlmostEqual(groups[-1]['saved_pct'], 36.286066, places=6)

    def test_same_circuit_different_initial_order(self):
        case = dict(circuit=[[0, 1]], stacks=[[], [], [0, 1], []])
        other = dict(circuit=[[0, 1]], chip_state=dict(
            compute=[], spam=[], storage=[], tempstorage=[0, 1]))
        self.assertTrue(budget.same_input(case, other))
        other['chip_state']['tempstorage'].reverse()
        self.assertFalse(budget.same_input(case, other))

    def test_missing_trajectory_is_not_a_win(self):
        cases = budget.load_cases()
        cases[0]['runs']['x'] = [None, '']
        with self.assertRaisesRegex(ValueError, 'X trajectory'):
            list(budget.by_size(cases))
