"""Independent checks for the unified Lougovski interval table."""

import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/w_joint_bounds.py"
spec = importlib.util.spec_from_file_location("w_joint_bounds_tested", SCRIPT)
joint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(joint)


class JointBoundsTests(unittest.TestCase):
    def test_full_point_set_and_csv_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "metrics.json"
            data = joint.run(path)
            csv_path = path.with_name("comparison.csv")
            raw = csv_path.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(raw.count(b"\n"), 38)
            with csv_path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 37)
            self.assertEqual(data["counts"], {"2+2": 12, "1+3": 7, "separable": 18})
            self.assertEqual(sum(data["summary"].values()), 37)
            self.assertTrue(
                all(
                    float(r["minimum_lower"]) <= float(r["minimum_upper"]) + 1e-8
                    for r in rows
                )
            )

    def test_model_and_exact_class_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = joint.run(Path(tmp) / "metrics.json")
        self.assertEqual(data["model"]["q"], 0.1)
        self.assertEqual(data["model"]["eta"], {"11": 0.5, "12": 0.55})
        for row in data["records"]:
            if row["cut"] == "2+2":
                self.assertAlmostEqual(
                    row["minimum_lower"], row["minimum_upper"], places=12
                )
        exact_singleton = next(
            r
            for r in data["records"]
            if (r["figure"], r["cut"], r["R"]) == (11, "1+3", 0.2)
        )
        self.assertAlmostEqual(
            exact_singleton["minimum_lower"], exact_singleton["minimum_upper"], places=9
        )

    def test_certificate_replaces_coarse_product_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = joint.run(Path(tmp) / "metrics.json")
        row = next(
            r
            for r in data["records"]
            if (r["figure"], r["cut"], r["R"]) == (12, "separable", 0.5)
        )
        self.assertEqual(
            row["lower_source"], "W_CERTIFICATE complete global certificate"
        )
        self.assertGreater(row["minimum_lower"], row["tolerance_high"])
        self.assertEqual(row["verdict"], "排除")


if __name__ == "__main__":
    unittest.main()
