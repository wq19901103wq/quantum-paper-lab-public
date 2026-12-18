import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/fujii_shared_settings.py"


class SharedSettingsTests(unittest.TestCase):
    def test_identity_overlap_and_missing_points(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True
            )
            data = json.loads(target.read_text(encoding="utf-8"))
            identity = data["data_identity"]
            self.assertTrue(identity["fig8_N5_equals_fig5_middle_instances_and_values"])
            self.assertTrue(identity["fig5_right_J1_couplings_equal_fig5_middle"])
            self.assertTrue(identity["fig5_right_J1_V10_capacity_values_equal_fig8_N5"])
            self.assertEqual(identity["instances"], 20)
            self.assertEqual(data["point_rows"], 112)
            self.assertGreater(data["missing_fig8_markers_preserved"], 0)
            self.assertEqual(
                data["summaries"]["fig5_middle_vs_fig8_N5:STM"]["points"], 48
            )
            self.assertEqual(
                data["summaries"]["fig5_right_J1_V10_vs_fig8_N5:PC"]["points"], 8
            )

    def test_csv_has_lf_and_preserves_marker_blanks(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True
            )
            raw = target.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            with target.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 112)
            missing = [r for r in rows if r["fig8_marker_missing"] == "True"]
            self.assertTrue(missing)
            self.assertTrue(
                all(r["fig8_paper"] == "" and r["tol_fig8"] == "" for r in missing)
            )


if __name__ == "__main__":
    unittest.main()
