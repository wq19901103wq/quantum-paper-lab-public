import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "w_shared_witness.py"
SPEC = importlib.util.spec_from_file_location("w_shared_witness_tested", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class SharedWitnessTests(unittest.TestCase):
    def test_targets_are_the_fully_separable_curve(self):
        _, targets, _ = module.load_inputs()
        self.assertEqual(len(targets), 18)
        self.assertAlmostEqual(targets[(12, 0.1)], 0.66973666)
        self.assertAlmostEqual(targets[(11, 0.1)], 0.66715694)

    def test_archived_witness_constraints_and_base_value(self):
        _, _, cohorts = module.load_inputs()
        witness = next(w for w in cohorts["witnesses"] if w["R"] == 0.1)
        components, q = module.input_singles(witness["components"])
        self.assertAlmostEqual(q, 0.1, places=12)
        self.assertAlmostEqual(
            module.delta_for(components, q, 0.55),
            witness["observed"]["delta"],
            places=10,
        )

    def test_interval_bound_covers_dense_samples(self):
        span, _, cohorts = module.load_inputs()
        witness = next(w for w in cohorts["witnesses"] if w["R"] == 0.4)
        components, q = module.input_singles(witness["components"])
        upper, _, _ = module.certified_upper(
            components, q, 12, span["low"], span["high"], bins=128
        )
        theta0 = math.asin(math.sqrt(module.BASE_ETA[12]))
        for i in range(1001):
            d = span["low"] + (span["high"] - span["low"]) * i / 1000
            value = module.delta_for(components, q, math.sin(theta0 + d) ** 2)
            self.assertLessEqual(value, upper + 1e-12)

    def test_cli_writes_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(out.read_text(encoding="utf-8"))
            with out.with_name("comparison.csv").open(
                encoding="utf-8", newline=""
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 12)
            self.assertEqual(len(data["records"]), 12)
            self.assertTrue(
                out.with_name("comparison.csv").read_bytes().endswith(b"\n")
            )
            self.assertEqual(
                sum(r["status"] == "缺少该 R 的归档见证" for r in data["records"]), 4
            )
            excluded = {
                (r["figure"], r["R"]) for r in data["records"] if r["status"] == "排除"
            }
            self.assertEqual(excluded, {(12, 0.1), (12, 0.3)})
            for row in rows:
                if row["witness_source"]:
                    self.assertNotEqual(row["baseline_delta"], "")


if __name__ == "__main__":
    unittest.main()
