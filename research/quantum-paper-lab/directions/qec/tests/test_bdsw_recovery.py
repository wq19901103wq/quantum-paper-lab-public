"""Exact recovery tests, including original-source contradictions."""
import csv
import importlib.util
import json
import math
from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import bdsw_recovery as recovery


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = recovery.evaluate()

    def test_full_enumeration_and_normalization(self):
        self.assertEqual(len(self.rows), 2048)
        for channel in self.metrics['channels'].values():
            counts = channel['counts']
            self.assertEqual([sum(v[w] for v in counts.values()) for w in range(6)],
                             [math.comb(5,w)*3**w for w in range(6)])
            total = [sum(p['numerator_ascending_F'][i]
                         for p in channel['polynomial'].values()) for i in range(6)]
            self.assertEqual(total, [243,0,0,0,0,0])
            for f in (Fraction(0),Fraction(1,4),Fraction(3,4),Fraction(1)):
                for label, coeff in counts.items():
                    direct = sum(c*f**(5-w)*((1-f)/3)**w for w,c in enumerate(coeff))
                    expanded = sum(Fraction(c,243)*f**i for i,c in enumerate(
                        channel['polynomial'][label]['numerator_ascending_F']))
                    self.assertEqual(direct,expanded)

    def test_fixed_recovery_and_paper_target(self):
        c = self.metrics['channels']
        self.assertEqual(c['figure18']['counts']['I'], [1,15,0,60,135,45])
        self.assertEqual(c['eq77_78']['counts']['I'], [1,13,4,68,115,55])
        self.assertEqual(c['eq77_78']['ambiguous_syndromes'],2)
        self.assertEqual(c['eq77_78']['missing_syndromes'],2)
        self.assertFalse(c['eq77_78']['physical_channel'])
        # Every stored correction comes from the archived Table 3, not the tested output.
        table = {r['measurement']:r['final'][:2] for r in recovery.five.references()}
        for row in self.rows:
            self.assertEqual(row['recovery'],table[row['measurement']])

    def test_codewords_exact_and_swap_invariance(self):
        c = self.metrics['codewords']
        self.assertEqual(c['amplitude_max_difference'],'1/4')
        self.assertEqual(c['projector_max_difference'],'0')
        self.assertTrue(c['swapped_columns_exact'])
        for result in c['correction'].values():
            self.assertEqual(result,dict(ordered_pairs=256,eq89_max='0',eq90_max='0'))
        self.assertTrue(all(x in (1,-1) for x in c['figure18_stabilizer_signs']))
        self.assertEqual(c['full_recovery_success_set_difference'],0)
        self.assertEqual(c['swapped_full_recovery_counts'],[1,15,0,60,135,45])

    def test_independent_reference_keeps_coordinate_mismatch(self):
        c = self.metrics['independent']
        self.assertTrue(c['commuting'])
        self.assertEqual(c['group_size'],16)
        self.assertEqual(c['unique_single_error_syndromes'],16)
        self.assertEqual(c['counts'],self.metrics['channels']['figure18']['counts'])
        self.assertEqual(self.metrics['independent_success_set_difference'],360)
        self.assertEqual(self.metrics['codewords']['stabilizer_eigenvalues']['paper'],[None]*4)

    def test_output_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'nested'/'metrics.json'
            recovery.run(output)
            self.assertEqual(json.loads(output.read_text()),self.metrics)
            raw = output.with_name('comparison.csv').read_bytes()
            self.assertNotIn(b'\r',raw)
            with output.with_name('comparison.csv').open(newline='') as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),2048)


if __name__ == '__main__':
    unittest.main()
