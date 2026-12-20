import math
from pathlib import Path
from functools import reduce
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duer_vidal_cirac_ghz_w as dv


class DuerVidalCiracGhzW(unittest.TestCase):
    def test_local_maps_really_reach_canonical_classes(self):
        # A nontrivial GHZ-class state: the inverse local maps must remove all
        # six mixed-basis amplitudes, not merely preserve its 3-tangle.
        angles = (0.43, 0.61, 0.72)
        c, s = [math.cos(x) for x in angles], [math.sin(x) for x in angles]
        phase, delta = 0.37, 0.29
        product = reduce(np.kron, ([c[i], s[i]] for i in range(3)))
        raw = math.cos(delta) * dv.state_vec("000") + math.sin(delta) * np.exp(1j * phase) * product
        ghz_maps = [np.array([[1, -c[i] / s[i]], [0, 1 / s[i]]], dtype=complex) for i in range(3)]
        got = dv.apply_local_maps(raw, ghz_maps)
        expected = math.cos(delta) * dv.state_vec("000") + math.sin(delta) * np.exp(1j * phase) * dv.state_vec("111")
        np.testing.assert_allclose(got, expected, atol=1e-14)
        self.assertTrue(all(abs(np.linalg.det(m)) > 0 for m in ghz_maps))

        weights = np.array([0.13, 0.21, 0.26])
        vacuum = 1 - weights.sum()
        raw_w = (math.sqrt(vacuum) * dv.state_vec("000") + math.sqrt(weights[0]) * dv.state_vec("001")
                 + math.sqrt(weights[1]) * dv.state_vec("010") + math.sqrt(weights[2]) * dv.state_vec("100"))
        shear = [np.array([[1, -math.sqrt(vacuum / weights[2])], [0, 1]], dtype=complex), np.eye(2), np.eye(2)]
        scaled = dv.apply_local_maps(dv.apply_local_maps(raw_w, shear),
                                     [np.diag([1, 1 / math.sqrt(w)]) for w in reversed(weights)])
        np.testing.assert_allclose(scaled / np.linalg.norm(scaled), dv.W, atol=1e-14)

    def test_ghz_vs_w_measures(self):
        self.assertAlmostEqual(dv.three_tangle(dv.GHZ), 1.0, places=12)
        self.assertAlmostEqual(dv.three_tangle(dv.W), 0.0, places=12)
        rho_w12 = dv.reduced_two_qubit(dv.W, (0, 1))
        self.assertAlmostEqual(dv.concurrence_2q(rho_w12), 2.0 / 3.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dv.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["slocc_conversions_ok"])
            self.assertLess(res["slocc_conversion_max_error"], 1e-9)
            self.assertTrue(res["ghz_w_invariant_checks_ok"])


if __name__ == "__main__":
    unittest.main()
