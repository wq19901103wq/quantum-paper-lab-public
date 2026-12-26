import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import hhpw_circuits as q


class Circuits(unittest.TestCase):
    def test_sizes_and_noiseless(self):
        for label, spec in q.resources().items():
            self.assertEqual((spec["delta_d"], spec["delta_rate"], spec["delta_outputs"]), (0, 0, 0))
            state = q.circuit(label, np.zeros((1, spec["total"])))
            self.assertEqual(state.shape[1], 2**spec["outputs"])
            np.testing.assert_allclose(state[0], np.eye(state.shape[1])[0], atol=1e-13, rtol=0)

    def test_physical_steane(self):
        rng = np.random.default_rng(15)
        x, y, z = [rng.uniform(-.4, .4, (40, k)) for k in (7, 7, 1)]
        got = q.estimate(q.circuit(7, np.hstack([z, x, y])))
        direct = q.old.simulate_steane_batch(.4, 40, np.random.default_rng(15))
        np.testing.assert_allclose(got, direct, rtol=0, atol=1e-12)

    def test_four_faults(self):
        for weight, expected in [(1, [0]*4), (2, [12, 12, 12, 21])]:
            idx = np.array(list(q.combinations(range(18), weight)))
            angles = np.zeros((len(idx), 18))
            np.put_along_axis(angles, idx, np.pi, axis=1)
            np.testing.assert_allclose((q.four(angles)**2).sum(axis=0), expected, atol=1e-12)

    def test_pair_cosets(self):
        # Single error support just before final readout, no other faults.
        for label, expected in [(16, [500, 724, 1044]), (20, [192]*3)]:
            n = q.CODES[label][0]
            words = np.array([int(w) for w in q.supports(label).flat if int(w).bit_count()==4])
            initial = np.zeros((len(words), 64))
            initial[:, 0] = 1
            zeros = np.zeros((len(words), 4*n))
            for j, target in enumerate(expected):
                fault = zeros.copy()
                fault[:, -n:] = ((words[:, None] >> np.arange(n)) & 1)*np.pi
                state = q.hyperbolic(initial, fault, label, j)
                for k in range(j+1, 3):
                    state = q.hyperbolic(state, zeros, label, k)
                self.assertAlmostEqual(8*(state[:, 1:]**2).sum(), target, places=8)

    def test_stabilizer_choices_and_pipeline(self):
        choices = q.additional_checks()
        self.assertEqual(q.Counter(c["C"] for c in choices), {3888: 6, 3696: 9})
        self.assertEqual([c["C"] for c in choices if c["chosen"]], [3888])
        p = 1e-8
        self.assertAlmostEqual(q.stochastic23(p)["weighted"]/p**7, 48645, delta=.02)


if __name__ == "__main__":
    unittest.main()
