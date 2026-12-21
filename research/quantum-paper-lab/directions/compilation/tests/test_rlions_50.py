"""Regression tests for the strict QV50 comparison."""
import contextlib
from io import StringIO
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import rlions_50 as search
import rlions_50_report as score
sys.path.pop(0)
SAVED = ROOT / 'results/rlions-50-20261221'


class TestQV50(unittest.TestCase):
    def test_cutoff_and_missing(self):
        trials = [dict(ready_s=t, steps=n) for t, n in [(1, 7), (2, 6), (3, 6), (4, 3)]]
        self.assertIsNone(search.select(trials, 0.99))
        self.assertEqual(search.select(trials, 2), 1)
        self.assertEqual(search.select(trials, 3.99), 1)
        self.assertNotIn('saved_pct', score.comparison([3, None], [6, 8]))
        self.assertEqual(score.comparison([2, 8], [4, 16])['saved_pct'], 50)
        self.assertEqual(score.comparison([3, 7], [4, 16])['saved_pct'], 50)

    def test_actions_and_input_must_match(self):
        c = search.inputs()[0]
        with self.assertRaises(ValueError):
            search.validate(c, c['runs']['x'][1][:-1])
        with self.assertRaises(ValueError):
            score.paired(c, dict(name='qv50_1', cap_s=c['heuristic_s']))

    def test_native_search_on_synthetic_qv50(self):
        rng = random.Random(1921)
        order = list(range(50))
        gates = []
        for _ in range(6):
            rng.shuffle(order)
            if not gates:
                stack = order.copy()
            gates.extend(zip(order[::2], order[1::2]))
        problem = dict(name='synthetic_0', ions=50, stacks=[[], [], stack, []],
                       circuit=gates, ops=len(search.preprocess(gates)))
        with TemporaryDirectory() as folder:
            binary = Path(folder) / 'planner'
            search.build(binary)
            td, fixed = [search.search(binary, problem, 30, arm)['trials'] for arm in search.ARMS]
        self.assertEqual(len(td), 5)
        self.assertEqual(len(fixed), 5)
        self.assertEqual(td[0]['actions'], fixed[0]['actions'])
        self.assertNotEqual(td[1]['weights'], search.INITIAL)
        self.assertTrue(all(t['weights'] == search.INITIAL for t in fixed))

    def test_all_saved_trajectories(self):
        with TemporaryDirectory() as folder, contextlib.redirect_stdout(StringIO()):
            out = Path(folder) / 'metrics.json'
            (out.parent / 'trials.jsonl.gz').symlink_to(SAVED / 'trials.jsonl.gz')
            score.report(out)
            actual = json.loads(out.read_text())
            self.assertEqual(actual, json.loads((SAVED / out.name).read_text()))
            self.assertEqual(out.with_name('comparison.csv').read_bytes(),
                             (SAVED / 'comparison.csv').read_bytes())
        self.assertFalse(actual['paper_reproduced'])
        self.assertEqual(actual['heuristic_register_order'], [1, 3, 2, 0])
        self.assertEqual(actual['heuristic_steps'], 1587761)
        self.assertEqual(actual['x_strict']['pairs'], 0)
        self.assertNotIn('saved_pct', actual['x_strict'])
        self.assertEqual(actual['conditional_batch_with_fallback']['min_saved'], 11907)
        self.assertEqual(actual['x_archive']['steps'], 1011625)
        for arm in search.ARMS:
            self.assertGreater(actual[arm]['min_margin_s'], 0)
            self.assertEqual(actual[arm]['rounds'], 500)
            self.assertEqual(actual[arm]['shorter'], 100)
        self.assertEqual(actual['td_vs_fixed']['saved'], 21451)
        self.assertEqual(actual['td_vs_fixed']['longer'], 11)
