import hashlib
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fujii_esn as esn
from fujii_esn_window import WINDOWS
from fujii_reservoir_capacity import test_r2 as independent
from simulate_fujii_esn import DELAYS, evolve, inputs, network, scores, targets


class Fig14(unittest.TestCase):
    def test_two_input_sequences(self):
        bits = np.array([1,0,0,1])
        both = evolve(np.array([[1.]]), np.array([[.4]]), bits, [.2, .9], 0)
        for k, (zero, rho) in enumerate([(-1,.2), (-1,.9), (0,.2), (0,.9)]):
            x = 0
            for i, bit in enumerate(bits):
                x = math.tanh(rho*x + .4*(1 if bit else zero))
                self.assertAlmostEqual(x, both[i,0,k])

    def test_spectrum(self):
        w, _ = network(10, 0)
        self.assertAlmostEqual(np.max(abs(np.linalg.eigvals(w))), 1.)

    def test_separate_regressions(self):
        bits = inputs(0)
        X = evolve(*network(10,0), bits, [.6])[:,:,0]
        Y = targets(bits, DELAYS)
        vals, rank = independent(X, Y)
        self.assertAlmostEqual(vals[0], vals[501])
        stm, pc = np.split(vals,2)
        got = scores(X, Y)
        expected = ((stm-stm[-1]).sum(), (pc-pc[-1]).sum(), (pc[1:]-pc[-1]).sum(),
                    pc[0]-pc[-1], stm[-1], pc[-1], rank)
        np.testing.assert_allclose(got, expected, atol=1e-9)
        np.testing.assert_allclose(np.array(scores(X, targets(bits, WINDOWS)))[[0,2]],
                                   [(stm[:51]-stm[-1]).sum(), (pc[1:11]-pc[-1]).sum()], atol=1e-9)
        archive = esn.load_trials(esn.ROOT/'trials.npz')
        np.testing.assert_allclose(archive[0,0,0,11], got, atol=1e-9)

    def test_refuse_duplicate_point(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'reference.csv'
            s = (esn.ROOT/'reference.csv').read_text()
            path.write_text(s+s.splitlines()[1]+'\n')
            with self.assertRaises(ValueError):
                esn.references(path)

    def test_reject_different_draws(self):
        data = esn.load_trials(esn.ROOT/'trials.npz')
        data[0,0,0,0,4] += 1e-4
        with self.assertRaises(ValueError):
            esn.with_window(data, esn.ROOT/'window.npz')

    def test_full_table(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder)/'metrics.json'
            metrics = esn.run(esn.ROOT/'reference.csv', esn.ROOT/'trials.npz', esn.ROOT/'window.npz', table)
            s = metrics['total']
            self.assertEqual((s['points'], s['both'], s['both_without_zero'], s['both_short']),
                             (640, 0, 604, 475))
            self.assertEqual([s[name]['passed'] for name in esn.AXES], [606,1,632,556,532])
            self.assertEqual(len(table.with_name('comparison.csv').read_text().splitlines()), 641)
            for name, sha in metrics['sha256'].items():
                self.assertEqual(sha, hashlib.sha256((esn.ROOT/name).read_bytes()).hexdigest())


if __name__ == '__main__':
    unittest.main()
