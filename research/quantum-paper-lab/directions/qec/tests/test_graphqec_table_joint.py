"""Offline checks for the complete same-code Table 1 comparison."""

import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/graphqec_table_joint.py"
spec = importlib.util.spec_from_file_location("table_joint", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class JointTests(unittest.TestCase):
    def test_all_cells_and_shot_units(self):
        data = m.table()
        self.assertEqual(len(data["records"]), 19)
        self.assertEqual(sum(r["code"].startswith("TCd") for r in data["records"]), 15)
        bb = [
            r
            for r in data["records"]
            if r["code"] == "BB144" and r["decoder"] == "GraphQEC"
        ][0]
        self.assertEqual(bb["shots_local"], 400000)
        self.assertAlmostEqual(bb["local_se_whole_shot"], 3.0132431554e-6, delta=1e-15)
        for row in data["records"]:
            self.assertLessEqual(row["delta_3se_low"], row["delta_3se_high"])
            self.assertGreater(row["paper_over_local"], 0)
        # No "passed" flags are accepted as verdicts; ranking is from recomputed rates.
        for code in ("BB72", "BB144", "TCd3", "TCd5", "TCd7", "TCd9", "TCd11"):
            rows = [r for r in data["records"] if r["code"] == code]
            self.assertEqual(len(rows), 2 if code.startswith("BB") else 3)

    def test_rank_and_single_cell_agreement_are_distinct(self):
        records = m.table()["records"]
        self.assertEqual(
            [(r["code"], r["decoder"]) for r in records if r["agreement"] != "within"],
            [],
        )
        self.assertTrue(all(r["agreement"] == "within" for r in records))
        first = m.table()["bb72_initial_only"]
        self.assertEqual((first["shots_local"], first["agreement"]), (80000, "outside"))
        bb = next(r for r in records if r["code"] == "BB72" and r["decoder"] == "BPOSD")
        self.assertEqual((bb["shots_local"], bb["local_wrong_bits"]), (400000, 192378))
        self.assertAlmostEqual(bb["local_rate"], 0.006914479512281246, places=14)
        baselines = [r for r in records if r["decoder"] != "GraphQEC"]
        self.assertEqual(len(baselines), 12)
        self.assertTrue(all(r["local_ratio_3se_low"] > 1 for r in baselines))
        d7 = [r for r in baselines if r["code"] == "TCd7"]
        self.assertNotEqual(
            min(d7, key=lambda r: r["local_rate"]),
            min(d7, key=lambda r: r["paper_count_rate"]),
        )

    def test_cli_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)], check=True
            )
            data = json.loads(out.read_text())
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertEqual(len(data["records"]), 19)
            self.assertNotIn(b"\r", raw)
            self.assertEqual(len(list(csv.DictReader(raw.decode().splitlines()))), 19)


if __name__ == "__main__":
    unittest.main()
