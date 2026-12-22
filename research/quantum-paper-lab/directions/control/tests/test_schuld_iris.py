"""核对干涉态、有限划分的保守界以及表 II 的逐例配对。"""
import csv
from itertools import combinations
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import schuld_iris as s
sys.path.pop(0)


class InterferenceTests(unittest.TestCase):
    def test_postselection_against_explicit_hadamard(self):
        x = s.iris()
        train, test = next(s.splits(False))
        for mode in s.MODES:
            v = s.encode(x, train, mode)
            pairs = np.stack([np.repeat(v[test[:1]], 80, axis=0), v[train]])/np.sqrt(160)
            state = np.einsum('ab,bmi->ami', np.array([[1,1],[1,-1]])/np.sqrt(2), pairs)
            self.assertAlmostEqual((state**2).sum(), 1)
            expected = [(state[0, group]**2).sum() for group in (train < 50, train >= 50)]
            actual, _ = s.probabilities(v, train, test[:1])
            np.testing.assert_allclose(actual[0], expected, atol=1e-13, rtol=0)

    def test_fit_scope_and_copy_kernel(self):
        x = s.iris()
        train, test = next(s.splits(False))
        v = s.encode(x, train, 'linear')
        z = s.encode(x, train, 'copy_state')
        np.testing.assert_allclose(z@z.T, (v@v.T)**2, atol=1e-13)
        mapped = s.encode(x, train, 'map_first')
        self.assertFalse(np.allclose(z, mapped))
        x[test] *= 3
        np.testing.assert_array_equal(mapped[train], s.encode(x, train, 'map_first')[train])

    def test_forced_matches_enumeration_including_absent_test_class(self):
        labels = np.repeat([0, 1], 4)
        v = np.random.default_rng(17).normal(size=(8, 3))
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        w = (1+v@v.T)/2
        for k in range(4):
            trials = [idx for idx in combinations(range(8), 3) if sum(j < 4 for j in idx) == k]
            forced = [[], []]
            for i, c in enumerate(labels):
                possible = []
                for t in trials:
                    if i in t:
                        possible.append(sum(w[i,j]*(1 if labels[j] == c else -1)
                                            for j in range(8) if j not in t))
                if possible and max(possible) < -1e-11:
                    forced[c].append(i)
            self.assertEqual(s.forced(w, labels, (k, 3-k)), forced)

    def test_balanced_witnesses_and_unbalanced_rate(self):
        v = s.encode(s.iris(), slice(None), 'map_first')
        bounds, rows = s.split_bounds(v, 'map_first')
        self.assertEqual(rows[10]['forced_2'], '71 78')
        self.assertEqual(rows[10]['forced_3'], '107 120 134 135')
        self.assertAlmostEqual(bounds['balanced']['mean_error_lower'], .06)
        self.assertAlmostEqual(bounds['random']['mean_error_lower'], .06177092093)
        self.assertAlmostEqual(bounds['random']['perfect_once_upper'], .24288217948)

    def test_replay_pairs_and_full_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            result = s.run(out)
            with out.with_name('splits.csv').open() as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12000)
        self.assertFalse(result['map_first_zero_errors'])
        self.assertFalse(result['map_first_improved'])
        self.assertLess(result['max_class_joint_difference'], 1e-12)
        for scheme, fits in result['results'].items():
            for fit, modes in fits.items():
                for m, stat in modes.items():
                    self.assertEqual(stat['shared_wrong']+stat['corrected'], modes['linear']['wrong'])
                    self.assertEqual(stat['shared_wrong']+stat['introduced'], stat['wrong'])
                    self.assertAlmostEqual(stat['error'], stat['wrong']/20000)
        for i in range(0, len(rows), 6):
            group = rows[i:i+6]
            self.assertEqual(len({r['uci_test_rows'] for r in group}), 1)
            self.assertEqual(len(set(group[0]['uci_test_rows'].split())), 20)
        self.assertEqual(result['results']['random']['all']['map_first']['wrong'], 1807)
