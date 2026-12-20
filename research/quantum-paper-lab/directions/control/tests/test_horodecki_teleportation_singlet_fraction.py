import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import horodecki_teleportation_singlet_fraction as ht


class HorodeckiTeleportationSingletFraction(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ht.run(Path(tmp) / "metrics.json")
        self.assertFalse(res["paper_reproduced"])
        self.assertTrue(all(res["local_checks"].values()))
        self.assertLess(res["isotropic_channel_max_diff"], 1e-12)
        self.assertAlmostEqual(res["classical_teleportation_fidelity"]["2"], 2.0 / 3.0, places=12)
        for row in res["bound_entangled_checks"]:
            self.assertAlmostEqual(row["min_PT_eig"], 0.0, places=10)
            self.assertTrue(row["values_are_upper_bounds"])
            self.assertAlmostEqual(row["embedded_bell_overlap"], 2*row["b"] / (7*row["b"] + 1), places=12)
            self.assertLessEqual(row["f_max"], row["classical_f"] + 1e-12)
        for row in res["conclusive_filter"]:
            self.assertAlmostEqual(row["p_succ"], row["p_formula"], places=12)
            self.assertAlmostEqual(row["F_filt"], 1.0, places=10)
            self.assertAlmostEqual(row["f_filt"], 1.0, places=10)

        quasi = res["quasidistillation"]
        for low, high in zip(quasi, quasi[1:]):
            self.assertLess(low["F_filt"], high["F_filt"])
            self.assertGreater(low["p_succ"], high["p_succ"])

    def test_bell_phase_in_filter_branch(self):
        for sign, expected in ((1, 1.0), (-1, 0.0)):
            v = np.array([1, 0, 0, sign]) / np.sqrt(2)
            probability, fraction = ht.filter_branch(np.outer(v, v), np.eye(4))
            self.assertAlmostEqual(probability, 1, places=12)
            self.assertAlmostEqual(fraction, expected, places=12)

    def test_positive_correlation_determinant(self):
        # The normalized symmetric projector is separable and has T = I/3.
        swap = np.eye(4)[[0, 2, 1, 3]]
        fraction, _ = ht.horodecki_2qubit_fmax((np.eye(4) + swap) / 6)
        self.assertAlmostEqual(fraction, 1/3, places=12)
        with self.assertRaises(ValueError):
            ht.horodecki_2qubit_fmax(ht.horodecki_ppt_bound_entangled(0.5))


if __name__ == "__main__":
    unittest.main()
