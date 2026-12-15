"""Run with python3 -B -m unittest discover -s tests -p test_sivak_fields.py."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from sivak_fields import analyze, covariance, contrast


class FieldsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = analyze()

    def test_frozen_reconstruction_and_finite_difference(self):
        r = self.result
        self.assertEqual(r['independent_counts'], 226)
        self.assertEqual(r['existing_shots'], 4378853376)
        self.assertEqual(r['centres'], list(range(220, 331, 10)))
        self.assertEqual(r['new_training_shots'], 0)
        self.assertEqual(r['new_decoding_shots'], 0)
        self.assertLessEqual(r['checks']['archive_max_abs_error'], 1e-8)
        self.assertLessEqual(r['checks']['numeric_max_scaled_error'], 1e-4)
        for actual, expected in zip(r['values_pct'],
                                    [-6.861760, 1.581974, -7.255667, 1.819729]):
            self.assertAlmostEqual(actual, expected, places=5)
        overall = [x for x in r['comparisons'] if x['field']=='overall']
        for row, expected in zip(overall, [-2.639480, -2.727127]):
            self.assertAlmostEqual(row['change_pct'], expected, places=5)
        for row in r['comparisons']:
            if row['field'] != 'overall':
                self.assertIsNone(row['paper_change_pct'])

    def test_covariance_and_source_decomposition(self):
        r = self.result
        c, ref, policy = (r[k] for k in ('covariance_pp2',
                         'shared_reference_covariance_pp2', 'policy_covariance_pp2'))
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(c[i][j], c[j][i], places=10)
                self.assertAlmostEqual(c[i][j], ref[i][j]+policy[i][j], places=10)
                self.assertLessEqual(c[i][j]**2, c[i][i]*c[j][j]+1e-9)
        # Disjoint field policy counts have no covariance; shared reference does.
        self.assertEqual(policy[0][1], 0)
        self.assertGreater(ref[0][1], 0)
        for row in r['contrasts']:
            self.assertAlmostEqual(row['se_pp']**2,
                                   row['shared_reference_variance_pp2']+
                                   row['policy_variance_pp2'], places=9)
        self.assertAlmostEqual(r['contrasts'][0]['se_pp'], 9.32602368, places=6)
        self.assertAlmostEqual(r['contrasts'][2]['se_pp'], 1.38010868, places=6)

    def test_shared_count_cancellation(self):
        # A shared derivative cancels in B-A; treating outputs independent fails.
        c = covariance([{'s': 3, 'a': 2, 'b': 0},
                        {'s': 3, 'a': 0, 'b': 4}],
                       {'s': 5, 'a': 7, 'b': 11}, ['s','a','b'])
        self.assertEqual(c, [[73,45],[45,221]])
        self.assertAlmostEqual(contrast(c,0,1), math.sqrt(204))
        self.assertEqual(contrast(c,0,0), 0)


if __name__ == '__main__':
    unittest.main()
