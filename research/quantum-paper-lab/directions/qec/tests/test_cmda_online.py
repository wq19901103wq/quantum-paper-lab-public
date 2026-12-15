import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import cmda_online as online


class Estimation(unittest.TestCase):
    def test_one_shared_fault_and_two_boundaries(self):
        # v0 = a xor c, v1 = b xor c. Enumerate all latent error patterns.
        moments = np.zeros((2,2))
        p = [.03, .06, .085]
        for k in range(8):
            a,b,c = bits = [(k>>j)&1 for j in range(3)]
            x = [a^c, b^c]
            weight = np.prod([q if flag else 1-q for flag,q in zip(bits,p)])
            moments += weight*np.outer(x,x)
        inside, outside = online.estimates(moments, np.array([0]), np.array([1]), np.arange(2))
        np.testing.assert_allclose(inside, p[2], atol=1e-15)
        np.testing.assert_allclose(outside, p[:2], atol=1e-15)

    def test_degenerate_moments_raise(self):
        with self.assertRaises(ArithmeticError):
            online.estimates(np.diag([.5,0]), np.array([0]), np.array([1]), np.arange(2))

    def test_no_lookahead_and_retirement(self):
        nominal, n = online.drift._build_matcher(online.drift.DEFAULT_CIRCUIT.read_text())
        t = online.Tracker(nominal)
        obs = np.zeros((100,n), dtype=bool)
        obs[0,0] = True
        t.observe(obs)
        obs[:] = False
        for _ in range(18):
            t.observe(obs)
        with self.assertRaises(ValueError):
            t.matcher()
        t.observe(obs)
        self.assertEqual(t.counts.sum(),1)
        t.observe(obs)
        self.assertEqual(t.counts.sum(),0)
        p, clips = t.probabilities()
        self.assertEqual(clips,0)
        np.testing.assert_allclose(p, t.prior/3)
        renewed, _ = t.matcher()
        def structure(graph):
            return [(a,b,d['fault_ids']) for a,b,d in graph.edges()]
        self.assertEqual(structure(nominal), structure(renewed))

    def test_censored_shift(self):
        schedule = [1]*14 + [2]*14 + [3]*12
        self.assertEqual(online.shifts(schedule, [0]*14+[2]*12+[1]*2+[0]*12), [12.])

    def test_stationary_reference(self):
        d = online.drift
        circuit = d.DEFAULT_CIRCUIT.read_text()
        graph, _ = d._build_matcher(circuit)
        trial = online.stream('stationary', 0, graph, circuit, None)
        self.assertEqual(len(trial['block_errors']['online']), 300)
        expected = d._decode_block(graph, *d._sample_block(circuit,d.block_seed(0,20),100))
        self.assertEqual(trial['block_errors']['fixed'][0], expected)


if __name__ == '__main__':
    unittest.main()
