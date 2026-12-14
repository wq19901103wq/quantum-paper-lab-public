"""Exact BDSW comparisons; retain original-condition differences in evaluate()."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bdsw_codewords as b


class CodewordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = b.evaluate()

    def test_reference_signs_and_complement(self):
        code = b.paper_codewords()
        negative = {'00000', '11000', '01100', '00110', '00011', '10001'}
        positive = {'10010', '10100', '01001', '01010', '00101',
                    '11110', '11101', '11011', '10111', '01111'}
        for i in range(32):
            expected = -.25 if f'{i:05b}' in negative else .25 if f'{i:05b}' in positive else 0
            self.assertEqual(code[i, 0], expected)
            self.assertEqual(code[i, 1], code[i ^ 31, 0])
        np.testing.assert_allclose(code.conj().T @ code, np.eye(2), atol=1e-12, rtol=0)

    def test_transpose_not_adjoint(self):
        forward = np.eye(32, dtype=complex)
        for gate in b.GATES:
            forward = b.gate_matrix(gate) @ forward
        np.testing.assert_allclose(b.encoding_unitary(), forward.T, atol=1e-12, rtol=0)
        np.testing.assert_allclose(forward.conj().T @ forward, np.eye(32), atol=1e-12, rtol=0)
        ry = b.gate_matrix(('Ry', 1))
        np.testing.assert_allclose(ry[:2, :2], np.eye(2)/np.sqrt(2), atol=1e-12, rtol=0)
        self.assertAlmostEqual(ry[0, 16], 1/np.sqrt(2))
        self.assertAlmostEqual(ry[16, 0], -1/np.sqrt(2))

    def test_all_ordered_error_pairs(self):
        for name in ('paper_codeword_correction',):
            report = self.result[name]
            self.assertEqual(report['ordered_pairs'], 256)
            self.assertEqual(len({(r['i'], r['j']) for r in report['rows']}), 256)
            self.assertTrue(report['eq89_passed'])
            self.assertTrue(report['eq90_passed'])
        # An unencoded logical qubit must fail Eq.(90); catches empty or
        # accidentally diagonal-only error-pair implementations.
        bad = np.eye(32, dtype=complex)[:, [0, 16]]
        self.assertGreater(b.correction_conditions(bad)['eq90_max_absolute_difference'], .9)

    def test_common_phase_only(self):
        reference = b.paper_codewords()
        self.assertTrue(b.compare(1j*reference, reference)['amplitudes_passed'])
        changed = reference.copy()
        changed[:, 1] *= -1
        report = b.compare(changed, reference)
        self.assertFalse(report['amplitudes_passed'])
        self.assertTrue(report['subspace_passed'])

    def test_summary_keeps_primary_conditions(self):
        result = self.result
        json.dumps(result, allow_nan=False)
        primary = result['primary']
        self.assertEqual(primary['conditions']['ancilla'], '0000')
        self.assertEqual(primary['conditions']['rotation'], '(I+iY)/sqrt(2)')
        self.assertTrue(primary['conditions']['z_on_u1'])
        self.assertEqual(len(primary['amplitudes']), 64)
        self.assertEqual(len(result['diagnostics']['rows']), 64)
        self.assertEqual(primary['correction']['ordered_pairs'], 256)
        self.assertEqual(result['training_steps'], 0)
        # Current Fig.18 transcription gives the opposite logical labels
        # under these explicit conditions. Preserve, do not repair this by
        # choosing a different input, logical swap, or per-column phase.
        self.assertAlmostEqual(primary['amplitude_max_absolute_difference'], .25)
        self.assertLessEqual(primary['subspace_projector_max_absolute_difference'], 1e-12)
        np.testing.assert_allclose(b.circuit_codewords(), b.paper_codewords()[:, ::-1],
                                   atol=1e-12, rtol=0)
        self.assertFalse(primary['amplitudes_passed'])
        self.assertTrue(primary['correction']['eq89_passed'])
        self.assertTrue(primary['correction']['eq90_passed'])
        self.assertEqual(result['paper_reproduced'],
                         primary['amplitudes_passed'] and primary['subspace_passed']
                         and primary['correction']['eq89_passed']
                         and primary['correction']['eq90_passed'])


if __name__ == '__main__':
    unittest.main()
