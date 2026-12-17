import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import zen_joint_recovery as joint


class JointRecoveryTests(unittest.TestCase):
    def test_table_scoring_uses_joint_syndrome_mass_and_fixed_table(self):
        per = [[0.0, 0.0] for _ in range(16)]
        per[2] = [0.7, 0.3]
        self.assertAlmostEqual(joint.table_fail(per, 0), 0.3)
        self.assertAlmostEqual(joint.table_fail(per, 1 << 2), 0.7)

    def test_full_run_reports_pair_identity_and_printed_anchor(self):
        result = joint.run()
        self.assertEqual(result["screen"]["all_tables"], 65536)
        self.assertEqual(result["joint"]["order_classes"], 144)
        self.assertEqual(
            result["joint"]["candidate_pairs"], len(result["joint"]["hits"])
        )
        self.assertEqual(result["screen"]["fig9a_20_points_and_slope_candidates"], 60)
        self.assertEqual(result["joint"]["candidate_pairs"], 384)
        self.assertEqual(result["joint"]["unique_tables"], 16)
        self.assertEqual(result["joint"]["unique_classes"], 48)
        self.assertEqual(
            result["joint"]["per_class"][
                result["printed_order_original_table"]["class"]
            ]["candidate_pairs"],
            0,
        )
        pairs = {(x["class"], x["table"]) for x in result["joint"]["hits"]}
        self.assertEqual(len(pairs), result["joint"]["candidate_pairs"])
        self.assertEqual(result["printed_order_original_table"]["table"], "0x115e")
        self.assertEqual(result["printed_order_original_table"]["flag_points"], 13)
        self.assertEqual(result["printed_order_original_table"]["msmt_points"], 20)

    def test_cli_writes_lf_csv_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ROOT / "scripts/zen_joint_recovery.py"),
                    "--output",
                    str(out),
                ],
                cwd=ROOT,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            rows = list(csv.DictReader(raw.decode().splitlines()))
            data = json.loads(out.read_text())
            self.assertEqual(len(rows), data["joint"]["candidate_pairs"])
            self.assertEqual(len(rows), len(data["joint"]["hits"]))


if __name__ == "__main__":
    unittest.main()
