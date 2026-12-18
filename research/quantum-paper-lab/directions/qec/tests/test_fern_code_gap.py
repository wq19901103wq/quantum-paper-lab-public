import csv
import json
import importlib.util
from decimal import Decimal
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fern_code_gap.py"


class FernCodeGapTests(unittest.TestCase):
    def test_half_last_place_and_pairing(self):
        spec = importlib.util.spec_from_file_location("fern_code_gap", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.half_last_place("6.268(8)"), Decimal("0.0005"))
        self.assertEqual(mod.half_last_place("6.30965616"), Decimal("5E-9"))
        rows = mod.build_rows()
        self.assertEqual(len(rows), 44)
        self.assertEqual(sum(r["same_resolved_direction"] for r in rows), 42)
        for row in rows:
            if row["first_3se_pp"]:
                self.assertTrue(row["budget_first"])
            if row["second_3se_pp"]:
                self.assertTrue(row["budget_second"])
            self.assertAlmostEqual(
                row["local_minus_printed_gap_pp"],
                row["gap_pp_first_minus_second"] - row["printed_gap_pp"],
            )
        self.assertEqual(sum(r["same_zero_level_input"] for r in rows), 2)
        self.assertTrue(all(not r["infinity_inferred"] for r in rows))
        iv2 = next(
            r
            for r in rows
            if r["comparison"] == "five_minus_steane"
            and r["table"] == "IV"
            and r["level"] == "2"
        )
        self.assertLess(iv2["gap_pp_first_minus_second"], 0)
        self.assertAlmostEqual(
            iv2["gap_pp_first_minus_second"], -0.009551993312554, places=12
        )

    def test_cli_writes_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fern-code-gap" / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)],
                check=True,
                cwd=SCRIPT.parents[1],
            )
            data = json.loads(out.read_text(encoding="utf-8"))
            raw = (out.parent / "comparison.csv").read_bytes()
            self.assertEqual(data["counts"]["code_gap_rows"], 16)
            self.assertEqual(data["counts"]["finite_gain_rows"], 28)
            self.assertNotIn(b"\r", raw)
            with (out.parent / "comparison.csv").open(
                newline="", encoding="utf-8"
            ) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 44)


if __name__ == "__main__":
    unittest.main()
