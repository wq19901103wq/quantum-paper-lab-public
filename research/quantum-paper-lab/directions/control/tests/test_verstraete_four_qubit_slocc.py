import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verstraete_four_qubit_slocc as vs


class VerstraeteFourQubitSLOCC(unittest.TestCase):
    def test_complex_ghz_tangle_and_w_counterexample(self):
        ghz = np.zeros(8, dtype=complex)
        ghz[[0, 7]] = [np.sqrt(0.8), 1j * np.sqrt(0.2)]
        self.assertAlmostEqual(vs.three_tangle_pure(ghz), 0.64, places=10)
        w = np.zeros(8)
        w[[1, 2, 4]] = 1 / np.sqrt(3)
        self.assertAlmostEqual(vs.three_tangle_pure(w), 0, places=10)

    def test_complex_spectrum(self):
        # With a=1, b=i the squared roots include both positive and negative values.
        # Using R^dagger instead of R^T would erase the relative complex phases.
        v = vs.canonical_families(a=1, b=1j, c=0, d=0)["G_abcd"]
        _, _, R = vs.slocc_spectrum(v)
        eigenvalues = np.linalg.eigvals(R @ R.T)
        np.testing.assert_allclose(np.sort_complex(eigenvalues), [-0.5, 0, 0, 0.5],
                                   atol=1e-10, rtol=0)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vs.run(Path(tmp) / "metrics.json")
        self.assertFalse(res["paper_reproduced"])
        self.assertTrue(all(res["local_checks"].values()))
        self.assertAlmostEqual(res["ghz012_tangle"], 1.0, places=10)
        for row in res["families"]:
            self.assertLessEqual(row["max_power_sum_error"], 1e-10, row["family"])
        self.assertEqual(len(res["families"]), 9)
        self.assertEqual(res["w4_state"]["nonzero_slocc_eigs"], 0)
        self.assertAlmostEqual(res["w4_state"]["reduced_2qubit_concurrence"], 0.5, places=10)
        self.assertAlmostEqual(res["la4_a0_reduced_conc14"], 2.0 / 3.0, places=10)
        gf = res["generic_slocc_filter"]
        self.assertLess(gf["max_rho_I2_err"], 1e-8)
        self.assertLess(gf["filter_application_error"], 1e-10)
        self.assertGreater(gf["M1_after"], gf["M1_before"])
        self.assertGreater(gf["M4_after"], gf["M4_before"])
        self.assertTrue(gf["three_tangle_unitary_invariant"])


if __name__ == "__main__":
    unittest.main()
