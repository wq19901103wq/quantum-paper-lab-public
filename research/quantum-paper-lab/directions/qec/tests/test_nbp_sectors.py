import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from nbp_sectors import classify, legacy_checks, joint_estimate, logical_checks, sector_estimate
from nbp_toric import _gf2_rref, toric_graphs


class SectorTests(unittest.TestCase):
    def test_residual_classes(self):
        for graph in toric_graphs(8):
            h, g = (graph[key] for key in ("h_check", "h_stab"))
            logical = logical_checks(graph)
            checks = np.vstack([h, logical])
            self.assertFalse(((g @ checks.T) % 2).any())
            self.assertEqual(len(_gf2_rref(g)[1]) + len(_gf2_rref(checks)[1]), 128)
            string = np.zeros(128, dtype=int)
            string[0] = 1
            strings = np.zeros((4, 128), dtype=int)
            strings[0, :8] = strings[1, :64:8] = 1
            strings[2, 64:72] = strings[3, 64::8] = 1
            windings = strings[~((strings @ h.T) % 2).any(axis=1)]
            errors = np.vstack([np.zeros(128, dtype=int), g[0], windings, string])
            np.testing.assert_array_equal(classify(errors, graph, logical), [0, 1, 2, 2, 3])
            np.testing.assert_array_equal(classify(errors, graph, graph["logicals"]), [0, 1, 2, 2, 3])
            self.assertEqual(len(_gf2_rref(graph["c_mat"])[1]), 65)
            old = classify(windings, graph, legacy_checks(graph))
            np.testing.assert_array_equal(np.sort(old), [1, 2])

    def test_flagged_masks_other_sector_and_double_failure_counts_once(self):
        zero = np.zeros((4, 4))
        x = np.array([0.4, 0.1, 0.2, 0.3])
        z = np.array([0.5, 0.2, 0.2, 0.1])
        joint, variance = joint_estimate(x, z, zero, zero)
        np.testing.assert_allclose(joint, [0.2, 0.15, 0.28, 0.37])
        np.testing.assert_array_equal(variance, zero)
        self.assertAlmostEqual(joint[2:].sum(), 0.65)

    def test_exact_strata_have_no_sampling_variance(self):
        counts = np.array([[1, 0, 0, 0], [2, 0, 0, 0], [1, 0, 0, 1],
                           [2, 0, 0, 0], [1, 0, 0, 1]])
        rates, variance = sector_estimate(counts, np.array([0.25, 0.25, 0.25, 0, 0.25]))
        np.testing.assert_array_equal(rates, [0.75, 0, 0, 0.25])
        self.assertAlmostEqual(variance[3, 3], 0.25**3)
        self.assertAlmostEqual(variance[0, 3], -0.25**3)


if __name__ == "__main__":
    unittest.main()
