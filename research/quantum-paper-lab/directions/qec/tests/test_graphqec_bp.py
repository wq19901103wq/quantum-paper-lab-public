"""Regression tests for Table 1 including stream and uncertainty conventions."""

import copy
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bp as bp


class TableOne(unittest.TestCase):
    def test_report(self):
        result = bp.analyze()
        rows = result["comparison"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["shots"] for r in rows), 800000)
        self.assertEqual(
            sum(r["method"] == "BPOSD" and r["d"] > 5 and r["shots"] for r in rows),
            result["new_shots"],
        )
        for r in rows:
            n, d = r["shots"], r["d"]
            self.assertAlmostEqual((1 - (1 - 2 * r["local"]) ** d) / 2, r["errors"] / n)
            self.assertAlmostEqual(
                r["delta"], r["vs_print"] + r["print_value"] - r["initial"]
            )
            self.assertEqual(r["within"], abs(r["z"]) <= 3)
        self.assertEqual([r["errors"] for r in rows[:6:2]], [8583, 8471, 9506])

    def test_rounding_does_not_decide(self):
        a = bp.compare(7, "BPOSD", 80000, 9506)
        b = bp.archived(7, "ConcatMatching")
        self.assertEqual(a["print_value"], b["print_value"])
        self.assertNotEqual(a["initial"], b["initial"])
        self.assertFalse(bp.compare(7, "BPOSD", 80000, 12000)["within"])
        with self.assertRaises(ValueError):
            bp.compare(7, "BPOSD", 10000, 1166)

    def test_independent_sampling_uncertainty(self):
        a = bp.compare(7, "BPOSD", 80000, 9506)
        n = a["shots"]
        q = a["errors"] / n
        deriv = 1 / (7 * (1 - 2 * a["local"]) ** 6)
        self.assertAlmostEqual(a["local_se"], deriv * math.sqrt(q * (1 - q) / (n - 1)))
        self.assertAlmostEqual(
            a["author_csv_se"], a["initial_se"] * math.sqrt(1 - 1 / n)
        )
        self.assertAlmostEqual(
            (a["limit"] / 3) ** 2, a["initial_se"] ** 2 + a["local_se"] ** 2, places=15
        )

    def test_stream_failures(self):
        runs = [json.loads((bp.HERE / f"d7-{i}.json").read_text()) for i in range(8)]
        self.assertEqual(bp.combine(7, runs[::-1]), (9506, 294))
        with self.assertRaises(ValueError):
            bp.combine(7, runs[:-1])
        for key, bad in (
            ("rank", 1),
            ("seed", 42),
            ("shots", 0),
            ("input_sha256", runs[1]["input_sha256"]),
            ("predictions_sha256", runs[1]["predictions_sha256"]),
            ("dem_sha256", "0" * 64),
            ("missing", {}),
            ("environment", {}),
            ("errors", -1),
            ("detectors", 252),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                modified = copy.deepcopy(runs)
                modified[0][key] = bad
                bp.combine(7, modified)

    def test_idle_set(self):
        row = json.loads((bp.HERE / "d7-0.json").read_text())
        row["missing"]["0"] = row["missing"].pop("55")
        with self.assertRaises(ValueError):
            bp.validate_geometry(7, row)
