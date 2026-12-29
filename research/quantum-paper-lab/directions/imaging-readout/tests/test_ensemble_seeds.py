import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from ensemble_seeds import ARCHIVE, compare, estimates, repeated, run, validate


class SeedTest(unittest.TestCase):
    def test_separate_majorities_and_strict_ties(self):
        a = np.ones((2, 40, 2))
        a[0, :21, 1] = .5
        a[1, -21:, 1] = .5
        r = compare(a, np.ones(2))
        self.assertTrue(r['joint'])
        self.assertEqual(r['intersection'], 2)
        a[0, 0, 1] = 1
        self.assertFalse(compare(a, np.ones(2))['joint'])

    def test_lower_mean_and_robustness_do_not_imply_majority(self):
        a = np.full((2, 40, 2), .4)
        a[0, :, 1] += .001
        a[0, 0, 1] = .1
        row = compare(a, np.full(2, .4))
        self.assertLess(row['rmse_gap'], 0)
        self.assertEqual(row['below_noise'], [40, 40])
        self.assertEqual(row['lower_rmse'], 1)

    def test_incomplete_and_exact_intervals(self):
        fail = dict(joint=False, lower_rmse=1, lower_variance=0)
        passed = dict(joint=True, lower_rmse=21, lower_variance=22)
        self.assertNotIn('exact_95', repeated([fail]*7))
        self.assertAlmostEqual(repeated([fail]*8)['exact_95'][1], 1-.025**(1/8))
        self.assertAlmostEqual(repeated([passed]*8)['exact_95'][0], .025**(1/8))

    def test_changed_selection_or_weights_rejected(self):
        scores = json.loads((ARCHIVE/'scores.json').read_text())['models']
        name = next(iter(scores))
        study = json.loads((ARCHIVE/'search.json').read_text())['studies'][name]
        pair = scores[name]
        validate(study, pair)
        with self.assertRaises(ValueError):
            validate(dict(study, winner=(study['winner']+1) % 20), pair)
        with self.assertRaises(ValueError):
            validate(study, dict(pair, weights=pair['weights'][::-1]))
        with self.assertRaises(ValueError):
            validate(dict(study, members=study['members'][:-1]), pair)
        pair['ensemble_variance'][0] += 1
        with self.assertRaises(AssertionError):
            estimates(pair)

    def test_frozen_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            result = run(ARCHIVE, out)
            self.assertEqual(result, json.loads((ARCHIVE/out.name).read_text()))
            self.assertEqual(result['groups']['author']['lower_rmse'], 33)
            self.assertEqual(result['groups']['author']['lower_variance'], 28)
            self.assertEqual(result['new_seeds'], dict(complete=7, rmse=4, variance=4, joint=3))
            self.assertEqual(result['interrupted']['label-260126']['ensemble_updates'], 1125)
            self.assertEqual(result['failures']['label-260126']['epoch'], 9)
            for name in result['training']:
                row = result['groups'][name]
                self.assertGreater(row['rmse_gap'], 0)
                self.assertAlmostEqual(row['win_contribution']+row['loss_contribution'], row['rmse_gap'])
            self.assertEqual(len((out.parent/'comparison.csv').read_text().splitlines()),
                             1+40*result['new_seeds']['complete'])
