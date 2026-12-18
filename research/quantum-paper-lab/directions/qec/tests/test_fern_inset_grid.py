import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_inset_grid as grid


class InsetGridTests(unittest.TestCase):
    def test_inputs_and_all_five_boundaries(self):
        rows = grid.load_rows()
        self.assertEqual(len(rows), 58)
        self.assertEqual({r["curve"] for r in rows}, {"hashing", "single", "cascade"})
        counts = {
            name: sum(r["curve"] == name for r in rows)
            for name in ("hashing", "single", "cascade")
        }
        self.assertEqual(counts, {"hashing": 4, "single": 12, "cascade": 42})
        self.assertEqual(sum(not r["within_half_width"] for r in rows), 23)
        self.assertEqual(sum(r["smooth_within_half_width"] for r in rows), 58)
        for row in rows:
            paper = row["qz"] if row["fixed"] == "qX" else row["qx"]
            self.assertAlmostEqual(row["model_value"] - paper, row["delta_probability"])
            self.assertAlmostEqual(
                row["smooth_distance_eps"],
                (row["smooth_dx_eps"] ** 2 + row["smooth_dz_eps"] ** 2) ** 0.5,
            )

    def test_cli_writes_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "metrics.json"
            old_argv = __import__("sys").argv
            try:
                __import__("sys").argv = ["fern_inset_grid.py", "--output", str(target)]
                grid.main()
            finally:
                __import__("sys").argv = old_argv
            payload = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(payload["inset"]["direct_outside"], 23)
            csv_data = target.with_name("comparison.csv").read_bytes()
            self.assertIn(b"\n", csv_data)
            self.assertNotIn(b"\r\n", csv_data)
            self.assertEqual(csv_data.count(b"\n"), 59)


if __name__ == "__main__":
    unittest.main()
