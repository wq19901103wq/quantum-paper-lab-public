import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "zen_recovery_space", ROOT / "scripts/zen_recovery_space.py"
)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class RecoverySpaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = mod.run()
        assert cls.data == json.loads(
            (ROOT / "results/zen-recovery-space-20261217/metrics.json").read_text()
        )

    def test_full_table_space_and_partition(self):
        self.assertEqual(sum(self.data["coverage_histogram"].values()), 65536)
        self.assertEqual(self.data["table_counts"]["best_coverage_points"], 33)
        self.assertEqual(self.data["coverage_histogram"]["33"], 1)
        self.assertEqual(self.data["table_counts"]["best_table_hex"], "0x115e")
        self.assertEqual(self.data["table_counts"]["at_least_40_of_40"], 0)
        self.assertEqual(self.data["table_counts"]["all_conditions"], 0)

    def test_single_error_constraints_include_original_table(self):
        c = self.data["single_error_constraint"]
        self.assertFalse(c["conflicting_syndromes"])
        for key, bit in c["forced_table_bits"].items():
            self.assertEqual(bit, (0x115E >> int(key)) & 1)
        self.assertEqual(
            c["tables_satisfying_all_no_fault_and_single_fault_constraints"], 64
        )
        self.assertEqual(self.data["original_recovery_table"]["table_hex"], "0x115e")

    def test_original_metrics_and_joint_mass(self):
        self.assertEqual(self.data["original_recovery_table"]["graph_coverage"], 33)
        self.assertAlmostEqual(
            self.data["low_noise_ratio_original_table"], 4.3023, places=4
        )
        for mode in ("flag", "msmt"):
            self.assertEqual(len(self.data["points"][mode]), 20)
            self.assertTrue(
                all(
                    len(row["joint_mass_total"]) == 2
                    for row in self.data["points"][mode]
                )
            )


if __name__ == "__main__":
    unittest.main()
