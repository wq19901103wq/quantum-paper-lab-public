import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_concatenation as z


class ConcatenationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = z.compute()

    def test_counts_and_code(self):
        c, k = self.m["counts"], self.m["code"]["concatenated"]
        self.assertEqual((c["fig8a_H"], c["fig8a_CX"]), (3, 11))
        self.assertEqual((c["total_H"], c["total_CX"], c["total_gates"]), (45, 165, 210))
        self.assertEqual((c["data_qubits"], c["alarm_qubits"], c["total_physical_qubits"]), (49, 7, 64))
        self.assertEqual((k["n"], k["k"], k["d"], k["stabilizer_rank"]), (49, 1, 9, 48))
        self.assertEqual((k["minimal_logical_count_X"], k["minimal_logical_count_Z"]), (2401, 2401))

    def test_ideal_state_and_alarm(self):
        i, a = self.m["ideal"], self.m["ideal"]["alarm_block"]
        self.assertEqual((i["state_stabilizers_plus1"], i["checked_state_stabilizers"]), (49, 49))
        self.assertEqual((i["logical_Z_expectation"], i["logical_X_expectation"]), (1, 0))
        self.assertTrue(i["inner_prep_flags_all_Z_plus1"])
        self.assertEqual((a["inner_stabilizers_plus1"], a["logical_Z_expectation"],
                          a["logical_X_expectation"], a["physical_Z_plus1_count"]), (6, 1, 0, 0))
        self.assertFalse(a["all_physical_zero_required"])

    def test_single_fault_totals(self):
        s = self.m["single_fault"]
        self.assertEqual((s["cases"], s["alarmed"], s["unflagged"]), (2610, 1128, 1482))
        self.assertEqual((s["unflagged_state_weight_le4"], s["unflagged_code_weight_le4"]), (1347, 1219))
        self.assertEqual(s["unflagged_state_weight_lt_code"], 128)
        self.assertTrue(any("4-fault" in a for a in s["assumptions"]))

    def test_recovery_and_signature(self):
        self.assertEqual(self.m['single_fault']['two_level_css_decoder'], {'X': 0, 'Z': 128})
        self.assertIsNone(self.m['invisible_flip']['min_through_four'])
        self.assertEqual(self.m['invisible_flip']['through_two'], 623214)
        for i in range(7):
            self.assertEqual(z.after_hamming(1 << i), 0)
        self.assertEqual(z.after_hamming(127), 1)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "new" / "metrics.json"
            subprocess.run([sys.executable, "-B", z.__file__, "--output", str(out)], check=True)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["code"]["concatenated"]["d"], 9)
            raw = (out.parent / "comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            rows = list(csv.reader(raw.decode().splitlines()))
            self.assertEqual(rows[0], ["item", "paper", "local", "delta"])
            self.assertEqual(len(rows) - 1, 10)
            self.assertTrue(all(int(r[3]) == 0 for r in rows[1:]))


if __name__ == "__main__":
    unittest.main()
