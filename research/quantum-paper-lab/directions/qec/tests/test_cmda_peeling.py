import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import cmda_peeling as run


class PeelingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.circuit = run.drift.DEFAULT_CIRCUIT.read_text()
        cls.matcher, _ = run.drift._build_matcher(cls.circuit)

    def test_check_representation_and_priors(self):
        p = run.Peeling(self.matcher)
        self.assertEqual(p.h.shape, (24, 78))
        self.assertEqual(sorted(p.boundary.sum(axis=1)), [8, 16])
        self.assertTrue(np.all(p.augmented.sum(axis=0) == 2))
        self.assertEqual(sum(p.h.sum(axis=0) == 1), 24)
        for k, (_, _, data) in enumerate(self.matcher.edges()):
            prob = data['error_probability']
            self.assertAlmostEqual(p.llr[k], np.log((1-prob)/prob), places=12)
        x = np.random.default_rng(27).integers(0, 2, (78, 100), dtype=np.uint8)
        np.testing.assert_array_equal((p.boundary @ (p.h @ x % 2)) % 2, p.augmented[-2:] @ x % 2)

    def test_single_edges_and_repeats(self):
        p = run.Peeling(self.matcher)
        predictions = p.predict(p.h.T)
        np.testing.assert_array_equal((predictions != p.logical[:, None]).sum(axis=0), [0,21,0,0])
        np.testing.assert_array_equal(run.Peeling(self.matcher).predict(p.h.T[::-1]), predictions[::-1])
        np.testing.assert_array_equal(p.predict(np.zeros((1,24), dtype=bool)), np.zeros((1,4)))
        with self.assertRaises(ValueError):
            p.predict(np.zeros((2,23)))

    def test_counts_and_bit_order(self):
        h = np.zeros((10,32), dtype=int)
        h[:,[0,1,2,4,8,16,31]] = [29979,1,2,3,4,5,6]
        rows = list(run.summarize('stationary', h))
        for i,r in enumerate(rows):
            self.assertEqual(r['uf_only'], 10*(i+2))
            self.assertEqual(r['fixed_only'], 10)
            self.assertEqual(r['total_errors'], 10*(i+8))
            self.assertEqual(r['fixed_errors'], 70)
            self.assertAlmostEqual(r['delta_vs_fixed_pp'], (i+1)/300)
        with self.assertRaises(ValueError):
            list(run.summarize('stationary', h[:-1]))

    def test_noise_variants(self):
        arith = run.local_rates({0: 1., 1: 9.}, False)
        geom = run.local_rates({0: 1., 1: 9.}, True)
        self.assertEqual(arith('DEPOLARIZE2', [0, 1], False), [5.])
        self.assertEqual(geom('DEPOLARIZE2', [0, 1], False), [3.])
        self.assertEqual(geom('X_ERROR', [0, 1], False), [1., 9.])
        qubits = run.drift.physical_qubits(self.circuit)
        raw, centered = [next(run.inputs('heterogeneous', 0, qubits, False, c))
                         for c in (False, True)]
        q = sorted(qubits)
        np.testing.assert_allclose(centered('X_ERROR', q, False),
                                   np.exp(-.125)*np.array(raw('X_ERROR', q, False)))

    def test_replay_one_stream(self):
        old = json.loads(run.ARCHIVE.read_text())['streams']['stationary'][0]
        hist = run.stream('stationary', 0, self.matcher, run.Peeling(self.matcher), self.circuit, old)
        self.assertEqual(sum(hist), 30000)
        self.assertEqual(sum(hist[1::2]), sum(old['block_errors']['fixed']))
        old['block_errors']['fixed'][0] += 1
        with self.assertRaises(ValueError):
            run.stream('stationary', 0, self.matcher, run.Peeling(self.matcher), self.circuit, old)


if __name__ == '__main__':
    unittest.main()
