"""Tests of actual encode/noise/recover/partial-trace channels."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import bdsw_coherent as c


class CoherentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = c.evaluate()

    def test_all_cross_channels(self):
        m = self.metrics
        self.assertEqual(m['cross_checks'], 16*16*4)
        self.assertEqual(len(m['cross_rows']), 1024)
        self.assertLessEqual(m['cross_max_residual'], c.TOL)
        self.assertLessEqual(m['recovery_unitarity_residual'], c.TOL)
        self.assertTrue(m['passed'])

    def test_non_pauli_and_tp(self):
        singles = [x for x in self.metrics['cases'] if not x['case'].startswith('two_')]
        self.assertEqual(len(singles), 90)
        for x in self.metrics['cases']:
            self.assertLessEqual(x['physical_tp_residual'], c.TOL)
            self.assertLessEqual(x['logical_tp_residual'], c.TOL)
        for x in singles:
            self.assertLessEqual(x['identity_residual'], c.TOL)
            self.assertAlmostEqual(x['six_state_min'], 1, places=12)
            self.assertAlmostEqual(x['entanglement_fidelity'], 1, places=12)

    def test_counterexamples(self):
        cases = { (x['case'], x['mode']): x for x in self.metrics['cases'] }
        self.assertAlmostEqual(cases['two_X', 'none']['entanglement_fidelity'], 0)
        self.assertLess(cases['two_AD', 'none']['entanglement_fidelity'], .99)
        self.assertLess(cases['two_X', 'werner']['entanglement_fidelity'], .5)

    def test_physical_twirl_is_not_same_channel(self):
        # AD is nonunital before twirl, unital afterwards; all have same Fe.
        k = c.amplitude_damping(.5)
        def zero_population(ops):
            return sum(abs(op[0][0])**2+abs(op[0][1])**2 for op in ops)/2
        self.assertAlmostEqual(zero_population(k), .75)
        self.assertAlmostEqual(zero_population(c.twirl(k, 'pauli')), .5)
        f = lambda ops: sum(abs(op[0][0]+op[1][1])**2 for op in ops)/4
        self.assertAlmostEqual(f(k), f(c.twirl(k, 'werner')))

    def test_logical_labels_and_phase(self):
        d = c.Decoder()
        channel = d.channel([[]])
        self.assertAlmostEqual(channel[0][1][0][1], 1)
        # A decoder column swap really changes the logical channel.
        d.basis = d.basis[16:]+d.basis[:16]
        self.assertAlmostEqual(c.summarize(d.channel([[]]))['entanglement_fidelity'], 0)

    def test_output_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'metrics.json'
            c.run(p)
            self.assertTrue(json.loads(p.read_text())['passed'])
            raw = p.with_name('comparison.csv').read_bytes()
            self.assertNotIn(b'\r', raw)
            with p.with_name('comparison.csv').open(encoding='utf-8', newline='') as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1120)


if __name__ == '__main__':
    unittest.main()
