import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vedral_ppt as v


class FullPPT(unittest.TestCase):
    def test_complex_separable_parametrization(self):
        samples = v.states(np.random.default_rng(15).uniform(0, 2*np.pi, (12, 79)))
        for y in samples:
            self.assertAlmostEqual(y.trace(), 1, places=12)
            self.assertGreaterEqual(min(np.linalg.eigvalsh(y)), -1e-12)
            self.assertGreaterEqual(min(np.linalg.eigvalsh(v.pt(y))), -1e-12)
        self.assertGreater(abs(samples[:, 0, 1].imag).max(), .01)
        bell = np.outer(v.vp.BELL_PHI_P, v.vp.BELL_PHI_P)
        self.assertAlmostEqual(min(np.linalg.eigvalsh(v.pt(bell))), -.5, places=12)

    def test_local_unitary_outside_x(self):
        s, _, er = v.vp.example_1(.3)
        rotated = v.U @ s @ v.U.conj().T
        self.assertGreater(abs(rotated[0, 1]) + abs(rotated[0, 2]), .01)
        sol, state = v.cone(rotated, explicit_psd=True)
        self.assertTrue(sol['accepted'])
        self.assertGreaterEqual(min(np.linalg.eigvalsh(v.pt(state))), -1e-12)
        self.assertLess(abs(sol['value']-er), 1e-5)

    def test_theorem_7_against_definition(self):
        row = v.pure(1/math.sqrt(2))
        self.assertAlmostEqual(row['bures'], 2-math.sqrt(2), places=7)
        self.assertAlmostEqual(row['eq42'], 1.)
        self.assertGreater(row['eq46_excess'], .3)
        row = v.pure(.4)
        self.assertGreater(row['schmidt_fidelity'], row['proposed_fidelity'])

    def test_literal_values(self):
        for name, (sigma, rho, er) in v.examples():
            if name.startswith(('ex2', 'ex3')):
                self.assertLess(v.printed(name, sigma, er), 0)
                self.assertGreater(v.vp.rel_entropy(sigma, rho), 0)
            self.assertAlmostEqual(er, v.vp.rel_entropy(sigma, rho), places=12)

    def test_matrix_only_examples_have_no_printed_value(self):
        base = Path(__file__).resolve().parents[1]/'results/vedral-ppt-20261226'
        rows = json.loads((base/'metrics.json').read_text())['examples']
        with (base/'examples.csv').open() as f:
            table = {r['case']: r for r in csv.DictReader(f)}
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r['printed'] is not None for r in rows), 8)
        for row, (name, (sigma, _, er)) in zip(rows, v.examples()):
            self.assertEqual(row['case'], name)
            self.assertEqual(row['printed'], v.printed(name, sigma, er))
            missing = name.startswith('ex4')
            self.assertEqual(row['deltas']['printed'] is None, missing)
            self.assertEqual(table[name]['printed'] == '', missing)
            self.assertTrue(row['original_supported'])

    def test_complete_figure(self):
        with tempfile.TemporaryDirectory() as d:
            csv = Path(__file__).resolve().parents[1]/'results/vedral-ppt-20261226/fig2-points.csv'
            stats = v.fig2(csv, Path(d)/'fig2.csv')
            self.assertEqual((stats['EF']['count'],stats['ER']['count']), (243, 239))
            self.assertFalse(stats['EF']['failed'] or stats['ER']['failed'])
