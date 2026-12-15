"""Checks independent of the paper targets, plus the fixed comparison grid."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import robust_waveforms as wf
from robust_waveforms_inputs import cross


class GateTests(unittest.TestCase):
    def test_constant(self):
        amplitude = -.25
        for phase in [0., np.pi/2, -.67]:
            pumps = np.tile(np.array([amplitude, phase])[:, None, None], (1, 1, 32))
            q = wf.propagate(pumps, np.array([0.]))[0, 0]
            s = np.sin(amplitude*np.pi)
            np.testing.assert_allclose(q, [np.cos(amplitude*np.pi), s*np.cos(phase),
                                          s*np.sin(phase), 0], atol=2e-14)

    def test_detuned_rotation(self):
        # In the rotating frame the constant drive has a -delta Z term.
        delta, amp = -.38, .71
        x = np.array([[0, 1], [1, 0]])
        z = np.diag([1, -1])
        axis = amp*x-delta*z
        w = np.hypot(amp, delta)
        end = np.diag(np.exp(-.5j*np.pi*delta*np.diag(z)))
        expected = end @ (np.eye(2)*np.cos(np.pi*w)-1j*axis*np.sin(np.pi*w)/w) @ end
        pulses = np.tile(np.array([amp, 0])[:, None, None], (1, 1, 4096))
        c, u, v, w = wf.propagate(pulses, np.array([delta]))[0, 0]
        np.testing.assert_allclose([c-1j*w, v-1j*u], expected[:, 0], atol=5e-8, rtol=0)

    def test_signed_fidelity_and_target(self):
        rect = wf.controls(wf.SOURCE, 128)['rectangular']
        q = wf.propagate(rect, np.array([0.]))
        self.assertLess(wf.observables(q)[1].max(), 1e-25)
        np.testing.assert_allclose(wf.observables(-q)[1], 2., atol=1e-13, rtol=0)

    def test_crossings(self):
        polygon = np.array([(0, 0), (3, 0), (3, 1), (1, 1), (1, 2),
                            (3, 2), (3, 3), (0, 3), (0, 0)])
        self.assertEqual(sorted(cross(polygon, 2)), [0, 1, 2, 3])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'metrics.json'
            wf.run(wf.SOURCE, path)
            m = json.loads(path.read_text())
            with path.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
        self.assertTrue(m['converged'])
        self.assertEqual(m['resolution_check']['training_decisions_changed'], 0)
        self.assertLess(m['max_norm_error'], 1e-11)
        self.assertFalse(m['paper_reproduced'])
        self.assertEqual(len(rows), 4345)
        self.assertEqual(sum(bool(r['low2']) for r in rows), 5)
        for r in rows:
            if not r['low']:
                self.assertEqual(r['paper_pulse_inside'], '')
                continue
            x = float(r['paper_pulse'])
            self.assertEqual(r['paper_pulse_inside'] == 'True',
                             any(float(r['low'+s]) <= x <= float(r['high'+s])
                                 for s in ('', '2') if r['low'+s]))
        counts = m['results']['training']
        self.assertEqual([counts[k]['hits'] for k in wf.METRICS], [187]*4+[59])
        self.assertEqual(counts['log10_error']['readable'], 179)
        self.assertEqual([m['results']['outside'][k]['hits'] for k in wf.METRICS],
                         [682, 682, 675, 636, 666])


if __name__ == '__main__':
    unittest.main()
