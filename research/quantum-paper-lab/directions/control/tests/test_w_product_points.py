"""Independent replay and full product-amplitude checks for missing R points."""

import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
SCRIPT = CONTROL / "scripts/w_product_points.py"
spec = importlib.util.spec_from_file_location("w_product_points_tested", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ProductPointTests(unittest.TestCase):
    def test_explicit_states_and_all_six_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(out.read_text(encoding="utf-8"))
            rows = data["records"]
            self.assertEqual(len(rows), 12)
            self.assertEqual(data["source_files"], list(module.FILES))
            by_r = {w["R"]: w for w in data["witnesses"]}
            self.assertEqual(set(by_r), {0.1, 0.2, 0.3, 0.4, 0.5, 0.6})
            for R in (0.2, 0.6):
                witness = by_r[R]
                self.assertLess(witness["max_constraint_error"], 1e-10)
                self.assertEqual(len(witness["components"]), 2)
                self.assertAlmostEqual(
                    sum(c["weight"] for c in witness["components"]), 1
                )
                for component in witness["components"]:
                    self.assertGreaterEqual(component["weight"], 0)
                    self.assertEqual(len(component["local"]), 4)
                    amplitudes = [1.0]
                    for pair in component["local"]:
                        norm = math.sqrt(sum(x * x for x in pair))
                        self.assertGreater(norm, 0)
                        normalized = [x / norm for x in pair]
                        amplitudes = [
                            amplitudes[k] * normalized[b]
                            for k in range(len(amplitudes))
                            for b in range(2)
                        ]
                    self.assertEqual(len(amplitudes), 16)
                    self.assertAlmostEqual(sum(x * x for x in amplitudes), 1, places=12)
            with out.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 12)
            self.assertTrue(
                out.with_name("comparison.csv").read_bytes().endswith(b"\n")
            )

    def test_interval_bound_covers_dense_evaluations(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            data = module.run(out)
        witness = next(w for w in data["witnesses"] if w["R"] == 0.2)
        mix, q, _ = module.input_singles(witness["components"])
        for figure in (11, 12):
            bound = witness["common_angle"][str(figure)]["interval_upper"]
            theta0 = math.asin(math.sqrt(module.BASE_ETA[figure]))
            lo, hi = data["angle_interval"]["low"], data["angle_interval"]["high"]
            for i in range(1001):
                offset = lo + (hi - lo) * i / 1000
                value = module.observe(mix, q, math.sin(theta0 + offset) ** 2)[0]
                self.assertLessEqual(value, bound + 1e-12)


if __name__ == "__main__":
    unittest.main()
