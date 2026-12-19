import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import w_phases as wp


class PhaseTest(unittest.TestCase):
    def test_input_ports(self):
        for port in range(1, 5):
            m = wp.network(12, port, 'click')
            eff = np.ones(4)
            eff[port-1] = .6
            np.testing.assert_allclose(m.T @ m, np.diag(eff), atol=1e-14)
            normalized = wp.network(12, port, 'eq30')
            np.testing.assert_allclose((normalized**2).sum(1), 1, atol=1e-14)
            self.assertGreater(np.max(abs(normalized @ normalized.T-np.eye(4))), .01)

    def test_ideal_limit(self):
        ideal = wp.matrix(11, 'output', 0, 'eq30')
        for R in (.1, .4, .6):
            expected = .5-.75*R
            self.assertAlmostEqual(wp.blocks(ideal, 2, R, 96, True), expected, places=11)
        pairs = wp.ideal_family(ideal, [('2+2', .4), ('2+2', .6)])
        np.testing.assert_allclose(pairs, [.2, .05], atol=1e-13)

    def test_change_only_signs(self):
        row = wp.witness(12, 'input', 'click', .4, 2)
        m = wp.network(12, 2, 'click')
        # Reconstruct the product without using the simulator's state builder.
        v = np.ones(1)
        for a in row['eps']:
            v = np.kron([1., a], v)
        v /= np.linalg.norm(v)
        np.testing.assert_allclose(v, row['psi'], atol=1e-14)
        single = v[[1, 2, 4, 8]]
        self.assertAlmostEqual(single @ single, .1, places=13)
        self.assertAlmostEqual(row['R'], .4, places=10)
        def delta(u):
            p = np.square(m @ u)
            return 1 - (p @ p)/sum(p)**2
        self.assertAlmostEqual(delta(single), row['delta'], places=13)
        self.assertGreater(delta(abs(single)), .39592262)
        self.assertLess(delta(single), .35)

    def test_arbitrary_propagation_phases(self):
        # The path to the selected output is unique. Align it by local phases.
        for port in range(4):
            a = np.roll(wp.separable(.4), port)
            first = np.kron(np.eye(2), [[np.sqrt(.55), 1j*np.sqrt(.45)],
                                        [1j*np.sqrt(.45), np.sqrt(.55)]])
            second = first[:, [0, 2, 1, 3]]
            for phase in ([0, 0, 0, 0], [.1, 2.8, 4.2, -.45]):
                m = second @ np.diag(np.exp(1j*np.array(phase))) @ first
                m[:, port] *= np.sqrt(.6)
                target = m[np.argmax(abs(m[:, port]))]
                probs = abs(m @ (a*np.exp(-1j*np.angle(target))))**2
                probs /= probs.sum()
                peak = probs.max()
                self.assertAlmostEqual(peak, .799780867618, places=10)
                self.assertLessEqual(1 - probs @ probs, 1-peak**2-(1-peak)**2/3+1e-14)

    def test_exclusions(self):
        rows = wp.exclusions(wp.archived())
        self.assertEqual(len(set((r['stage'], r['mode']) for r in rows)), 6)
        for r in rows:
            self.assertTrue(r['excluded'])
            self.assertAlmostEqual(np.linalg.norm(r['psi']), 1, places=13)
            self.assertAlmostEqual(r['q'], .1, places=11)

    def test_archive_coverage(self):
        folder = wp.REFERENCE.parent
        with (folder/'comparison.csv').open() as f:
            rows = list(csv.DictReader(f))
        metrics = json.loads((folder/'metrics.json').read_text())
        for sample, expected in [('original', 55), ('added', 61)]:
            selected = [r for r in rows if r['sample'] == sample and r['mode'] == 'click'
                        and r['input_port'] in ('', '2')]
            self.assertEqual(len({(r['figure'],r['cut'],r['R']) for r in selected}), expected)
            self.assertTrue(all(abs(float(r['fine'])-float(r['paper'])) <= .02 for r in selected))
        self.assertEqual(sum(r['excluded'] for r in metrics['phase_test']), 32)
        self.assertEqual(len(metrics['phase_test']), 36)
        self.assertLess(metrics['counts']['12/signed/2/original']['within'], 18)


if __name__ == '__main__':
    unittest.main()
