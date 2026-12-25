from itertools import product
from pathlib import Path
import sys
import math
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import raussendorf_cluster_qc as rc


class RaussendorfClusterQC(unittest.TestCase):
    def test_cluster_stabilizers(self):
        edges = [(0, 1), (1, 2), (2, 3)]
        self.assertLess(rc.check_stabilizers(rc.phase_gate_S(4, edges), 4, edges), 1e-12)

    def test_identity_hadamard_and_pi2_phase_gate(self):
        psi = rc.np.array([0.6, 0.8j])
        for outcomes in product((0, 1), repeat=4):
            with self.subTest(outcomes=outcomes):
                self.assertAlmostEqual(rc.run_rotation_5q(psi, 0.0, 0.0, 0.0, outcomes), 1.0, places=9)
                self.assertAlmostEqual(rc.run_hadamard_5q(psi, outcomes), 1.0, places=9)
                self.assertAlmostEqual(rc.run_phase_pi2_5q(psi, outcomes), 1.0, places=9)

    def test_min_measurements_pi2_exhaustive(self):
        feasible = rc.min_measurements_pi2()
        self.assertEqual(feasible[1], [])
        self.assertEqual(len(feasible[2]), 4)
        self.assertEqual(len(feasible[3]), 8)
        # the paper claims simultaneity only; two measurements suffice locally
        self.assertIn((round(math.pi / 2, 6), 0.0), [tuple(round(a, 6) for a in p) for p in feasible[2]])

    def test_cnot15_phase_sensitive_byproduct(self):
        # s2=s9=1 exposes the target-Z byproduct index; computational-basis inputs are blind.
        outcomes = {q: 0 for q in rc.CNOT15_MEASURED}
        outcomes[1] = 1   # s2
        outcomes[8] = 1   # s9
        iphi = (np.eye(4)[0] + 1j * np.eye(4)[3]) / math.sqrt(2.0)
        out, _ = rc.cnot15_branch(iphi.astype(complex), outcomes)
        out = out / np.linalg.norm(out)
        expected = rc._cnot15_expect(iphi.astype(complex), outcomes)
        self.assertAlmostEqual(abs(np.vdot(expected, out)) ** 2, 1.0, places=9)

    def test_cnot15_basis_and_branches(self):
        cnot = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=complex)
        for i in range(4):
            out, _ = rc.cnot15_branch(np.eye(4)[i].astype(complex), {q: 0 for q in rc.CNOT15_MEASURED})
            out = out / np.linalg.norm(out)
            expected = rc._cnot15_expect(np.eye(4)[i].astype(complex), {q: 0 for q in rc.CNOT15_MEASURED})
            self.assertAlmostEqual(abs(np.vdot(expected, out)) ** 2, 1.0, places=9)
        min_fid, branches, err = rc.check_cnot15(n_inputs=2, n_random_outcomes=4, seed=1)
        self.assertIsNone(err)
        self.assertAlmostEqual(min_fid, 1.0, places=9)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = rc.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])
        self.assertTrue(res["local_checks_passed"])
        self.assertEqual(res["gate_branches_checked"], 618)
        self.assertEqual(res["pi2_phase_gate"]["branches"], 64)
        self.assertAlmostEqual(res["pi2_phase_gate"]["min_fidelity"], 1.0, places=9)
        self.assertAlmostEqual(res["cnot15"]["min_fidelity"], 1.0, places=9)
        self.assertEqual(res["min_measurements_pi2"]["minimal_k"], 2)
        self.assertEqual(res["unchecked"], [])
        self.assertAlmostEqual(res["post_z_concurrence"], 1.0, places=9)
        self.assertAlmostEqual(res["persistency_bell_fidelity"], 1.0, places=9)


if __name__ == "__main__":
    unittest.main()
