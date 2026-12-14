"""Regression checks for the single-photon CPF simulation and its paper targets."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cpf_gate as cpf
import cpf_spectrum
import neutral_static


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [cpf.solve(a, *p) for a in cpf.A_VALUES for p in cpf.cases()]
        cls.table = {cpf.key(r): r for r in cls.rows}
        cls.comparison = list(cpf.compare(cls.table, cpf.peaks(cpf.branch(240, 0, 0))))

    def test_basis_sign_and_atom_reset(self):
        for j, k in ('hh', 'hv', 'vh', 'vv'):
            target = (-1 if j == k == 'h' else 1)/math.sqrt(2)
            np.testing.assert_allclose(cpf.basis(j, k), [target, target], atol=1e-12, rtol=0)

    def test_single_atom_agrees_before_switch(self):
        for g, decay in [(0, 0), (3, 1), (25/8, .325)]:
            previous = neutral_static.branch(1, g, 120, decay, cpf.DT)
            wave = cpf.branch(120, g, decay)
            n = len(previous['t'])
            for key, field in [('incident', 'f'), ('reflected', 'r')]:
                np.testing.assert_allclose(previous[key], wave[field][:n], rtol=0, atol=1e-12)
            self.assertAlmostEqual(previous['loss'], wave['loss']-wave['tail_loss'], delta=1e-12)
            self.assertEqual(wave['t'][n-1], wave['t'][n])
            self.assertAlmostEqual(wave['r'][n-1]-wave['r'][n], wave['f'][n-1])
            self.assertGreater(wave['tail_power'], 0)

    def test_balance_including_tail(self):
        for row in self.rows:
            self.assertLess(row['residual'], 1e-8)
            self.assertLess(row['final_energy'], 1e-20)
            self.assertAlmostEqual(row['Ps'], 1-(1-row['amplitude_deficit'])**2, delta=1e-8)
        self.assertLess(cpf.branch(120, 0, 0)['overlap'], -.98)
        self.assertGreater(cpf.branch(120, 3, 1)['overlap'], .99)

    def test_joint_and_separate_normalizations(self):
        row = self.table[1, 120, 3, 1]
        self.assertAlmostEqual(row['F'], .99320236, delta=1e-8)
        self.assertAlmostEqual(row['F_cond'], .99084651, delta=1e-8)
        self.assertGreater(row['Ps'], row['amplitude_deficit'])

    def test_diagnostic_against_spectrum(self):
        for p in cpf.cases():
            other = cpf_spectrum.solve(.25, *p)
            for k in ('F', 'Ps'):
                self.assertAlmostEqual(other[k], self.table[(.25, *p)][k], delta=1e-6)

    def test_reject_lost_duplicate_and_nonfinite_outputs(self):
        fine = self.rows[:22]
        self.assertEqual(cpf.check_rows(fine[::-1], fine), dict(F=0., Ps=0.))
        for rows in (fine[:1]+fine, fine[:-1]+fine[:1], fine[:1]+fine[2:],
                     [dict(fine[0], Ps=math.nan)]+fine[1:]):
            with self.assertRaises(ValueError):
                cpf.check_rows(rows, fine)

    def test_paper_values_and_scoring(self):
        expected = {'2a': [119.96127722, .12486179, 122.82019932, .12486179],
                    '2b': [.99869565, .99599978, .99419818, .99099896, .98709694],
                    '2c': [.11759518, .05409326, .03080673, .01981418, .0138133]}
        for panel, refs in expected.items():
            self.assertCountEqual(refs, [r['paper'] for r in self.comparison
                                         if r['figure']==panel and r['x']!='delay'])
        for panel, count, hits in [('2a', 3, 3), ('2b', 5, 1), ('2c', 5, 0), ('text', 1, 0)]:
            rows = [r for r in self.comparison if r['figure']==panel and r['within'] is not None]
            self.assertEqual(len(rows), count)
            self.assertEqual(sum(r['within'] for r in rows), hits)
            if panel == '2c':
                for r in rows:
                    self.assertLess(abs(r['delta_quarter']), .004)
                    self.assertLess(abs(r['amplitude_proxy']-r['paper']), .004)

    def test_phase_and_shape_conventions(self):
        scan = list(cpf.shape_scan(1))
        self.assertEqual(len(scan), 6)
        self.assertLess(max(abs(r['phase']) for r in scan), 1e-6)
        self.assertTrue(all(0 <= r['infidelity'] < 1e-4 for r in scan))
        self.assertGreater(max(r['L2'] for r in scan), 1e-4)


if __name__ == '__main__':
    unittest.main()
