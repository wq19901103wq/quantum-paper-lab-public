from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import eisert_nems_entanglement as en


class EisertNEMS(unittest.TestCase):
    def test_uncoupled_and_sudden_switch(self):
        K0 = en.chain_K(4, 0.0)
        G0 = en.evolve_cm(K0, 1.3, 0.0)
        self.assertAlmostEqual(en.log_negativity_pair(G0, 0, 3, 4), 0.0, places=13)
        K8 = en.chain_K(8, 0.1, periodic=False)
        G8 = en.evolve_cm(K8, 1.4, 0.1)
        self.assertGreater(en.log_negativity_pair(G8, 0, 7, 8), 0.15)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = en.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertGreater(res["two_oscillators_c0_4"]["max_E_N_direct_coupling"], 0.6)


if __name__ == "__main__":
    unittest.main()
