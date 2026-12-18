import importlib.util
import math
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/smith_dual_axes.py"
spec = importlib.util.spec_from_file_location("smith_dual_axes", SCRIPT)
smith = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smith)


class DualAxesTests(unittest.TestCase):
    def test_all_pauli_strings_and_normalization(self):
        for m in (1, 3, 5, 7):
            for basis in smith.BASES:
                joint = smith.enumerate_paulis(m, 0.071, 0.019, basis)
                self.assertAlmostEqual(math.fsum(joint.values()), 1.0, places=13)
                self.assertEqual(len(joint), 4 * (2 ** (m - 1)))

    def test_hadamard_requires_noise_and_basis_exchange(self):
        for m in (1, 3, 5, 7):
            for basis in smith.BASES:
                a = smith.enumerate_paulis(m, 0.071, 0.019, basis)
                b = smith.enumerate_paulis(
                    m, 0.019, 0.071, "X" if basis == "Z" else "Z"
                )
                ea = sum(smith.conditional_logical_entropy(a, k) for k in ("X", "Z"))
                eb = sum(smith.conditional_logical_entropy(b, k) for k in ("X", "Z"))
                self.assertAlmostEqual(ea, eb, places=13)

    def test_labels_are_not_physical_axis_transform(self):
        a = smith.enumerate_paulis(3, 0.071, 0.019, "Z")
        b = smith.enumerate_paulis(3, 0.071, 0.019, "X")
        self.assertNotAlmostEqual(
            sum(smith.conditional_logical_entropy(a, k) for k in ("X", "Z")),
            sum(smith.conditional_logical_entropy(b, k) for k in ("X", "Z")),
            places=7,
        )

    def test_physical_ratio(self):
        for p in (0.24, 0.28, 0.295):
            for ratio, expected in zip(smith.RATIOS, (9, 1 / 9)):
                x, z = smith.q_rates(p, ratio)
                self.assertAlmostEqual(x / z, expected)
                self.assertAlmostEqual(x + z - x * z, p)

    def test_rate_and_old_comparison_grid(self):
        result = smith.calculate()
        self.assertEqual(result["comparison_points"], 766)
        self.assertEqual(len(result["comparison_rows"]), 766 * 4)
        self.assertEqual(len(result["small_code_checks"]), 8)
        for row in result["small_code_checks"]:
            self.assertLess(row["joint_exchange_max_difference"], 1e-13)
            self.assertLess(
                max(map(abs, row["closed_rate_minus_pauli"].values())), 1e-13
            )
        counts = result["comparison_counts"]
        self.assertEqual(
            [
                counts[f"{r}:{b}"]["best_within"]
                for r in smith.RATIOS
                for b in smith.BASES
            ],
            [766, 348, 348, 766],
        )
        self.assertEqual(result["thresholds"]["qx_over_qz_9"]["Z"]["best_m"], 33)
        self.assertTrue(
            result["thresholds"]["qx_over_qz_9"]["Z"]["threshold_in_0.295_pm_0.0005"]
        )
        self.assertTrue(result["thresholds"]["qz_over_qx_9"]["Z"]["hash_below_0.274"])


if __name__ == "__main__":
    unittest.main()
