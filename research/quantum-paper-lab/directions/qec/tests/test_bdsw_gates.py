import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bdsw_gates as gates


class BDSWGatesTests(unittest.TestCase):
    def test_all_reference_entries(self):
        result = gates.simulate()
        json.dumps(result, allow_nan=False)
        for name in ('table1_unilateral', 'table1_bilateral', 'table1_bxor', 'table2'):
            with self.subTest(section=name):
                section = result[name]
                self.assertEqual(section['denominator'], 16)
                self.assertEqual(section['matched'], 16)
                self.assertLessEqual(section['max_absolute_error'], 1e-12)
                self.assertEqual(len(section['rows']), 16)

    def test_bxor_binary_rule_and_measurement(self):
        for row in gates.simulate()['table2']['rows']:
            s, t = row['input']
            expected = [str(int(s[0]) ^ int(t[0])) + s[1],
                        t[0] + str(int(s[1]) ^ int(t[1]))]
            self.assertEqual(row['actual'], expected)
            self.assertEqual(row['actual_flag'], 'P' if s[1] == t[1] else 'F')
            self.assertEqual(sum(row['actual_probability_powers']), 2)

    def test_global_phase_and_non_bell_residual(self):
        for label, ket in gates.BELL.items():
            actual, error = gates._identify(np.exp(0.37j) * ket, gates.BELL)
            self.assertEqual(actual, label)
            self.assertLessEqual(error, 1e-12)
        _, error = gates._identify(np.array([1, 0, 0, 0]), gates.BELL)
        self.assertGreater(error, 1e-12)

    def test_discrepancy_is_retained(self):
        section = gates._single([('I', np.eye(4))], [('00',) * 4])
        self.assertEqual(section['denominator'], 4)
        self.assertEqual(section['matched'], 1)
        self.assertEqual(section['rows'][0]['paper'], '00')
        self.assertEqual(section['rows'][0]['actual'], '11')
