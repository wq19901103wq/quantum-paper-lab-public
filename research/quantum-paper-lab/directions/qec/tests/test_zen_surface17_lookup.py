"""Tests for the Fig. 9b lookup-table audit and tie-break diagnostics."""

import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_fault_orders as zf
import zen_surface17_lookup as lookup


class ZenSurface17LookupTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = lookup.compute()
        cls.table = json.loads(lookup.TABLE.read_text())
        cls.zs = [w for w in cls.table["code_generators"]["Surface-17"] if "Z" in w]

    def test_author_repository_audit(self):
        audit = self.result["author_repository"]
        self.assertEqual(audit["commit"], "849341f5d7cf9051a721f5beb3bb4a6618e43e2a")
        self.assertFalse(audit["default_local_check"]["exists"])
        cached = audit["cached_fixed_commit_archive"]
        self.assertTrue(cached["all_recorded_blobs_match"])
        self.assertEqual(len(cached["files"]), 8)
        self.assertFalse(cached["decoder_or_recovery_map_present"])
        self.assertFalse(audit["published_fig9_decoder_table"])
        self.assertTrue(all(not f["search_hits"] for f in cached["files"]))

    def test_primary_lut_and_tie_break_invariance(self):
        diagnostics = self.result["diagnostics"]
        self.assertTrue(diagnostics["all_min_weight_parities_unique"])
        primary = diagnostics["luts"]["primary_lexicographic"]
        self.assertEqual(primary, zf.decoder_lut(self.zs))
        for name, lut in diagnostics["luts"].items():
            if name == "random_tiebreak_expected":
                continue
            self.assertEqual(lut, primary, name)
        variants = diagnostics["variants"]
        for name in ("reverse_lexicographic", "column_major_3x3",
                     "random_tiebreak_expected"):
            self.assertEqual(variants[name]["flag"]["out_of_tolerance_indices"],
                             [9, 10, 11, 12, 13, 14, 16])
            self.assertTrue(variants[name]["flag"]["identical_to_primary"])
            self.assertTrue(variants[name]["msmt"]["identical_to_primary"])
            self.assertEqual(variants[name]["flag"]["within_count"], 13)
            self.assertEqual(variants[name]["msmt"]["within_count"], 20)

    def test_archived_exact_values(self):
        for mode in ("flag", "msmt"):
            points = self.result[mode]["points"]
            self.assertEqual(len(points), 20)
            self.assertLess(max(p["rel_diff_saved"] for p in points), 2e-12)
            probes = self.result[mode]["low_p"]
            self.assertEqual([p["p"] for p in probes], [1e-6, 1e-5])
            self.assertLess(max(p["rel_diff_saved"] for p in probes), 2e-12)
            self.assertTrue(all(0.0 < p["exact"] < 1.0 for p in points))

    def test_figure_comparison_and_judgments(self):
        comparison = self.result["comparison"]
        self.assertEqual(comparison["flag_within_count"], 13)
        self.assertEqual(comparison["msmt_within_count"], 20)
        self.assertEqual(comparison["flag_out_of_tolerance_indices"],
                         [9, 10, 11, 12, 13, 14, 16])
        self.assertEqual(comparison["msmt_out_of_tolerance_indices"], [])
        self.assertFalse(comparison["within_ratio"])
        self.assertFalse(comparison["passed"])
        self.assertAlmostEqual(comparison["stabilizer_to_flag_ratio"],
                               4.302300114177722, places=12)
        self.assertAlmostEqual(comparison["paper_fit_ratio"], 15.1 / 2.98, places=15)
        flag = self.result["flag"]
        msmt = self.result["msmt"]
        self.assertAlmostEqual(flag["order"], 2.0000063021161365, places=9)
        self.assertAlmostEqual(msmt["order"], 1.999983165360065, places=9)
        self.assertTrue(flag["within_order"] and msmt["within_order"])
        self.assertEqual(flag["cx"], 16)
        self.assertEqual(msmt["cx"], 12)

    def test_tie_breaks_cannot_explain_seven_points(self):
        diagnostics = self.result["diagnostics"]
        floor = diagnostics["unrestricted_z_lut_floor"]["flag"]
        bad = self.result["comparison"]["flag_out_of_tolerance_indices"]
        for index in bad:
            point = self.result["flag"]["points"][index]
            self.assertTrue(point["paper_below_unrestricted_z_lut_floor"])
            self.assertLess(point["paper"], point["unrestricted_z_lut_floor"])
            self.assertLessEqual(point["unrestricted_z_lut_floor"],
                                 point["exact"] + 1e-15)
        self.assertEqual(floor["paper_below_floor_indices"],
                         [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19])
        self.assertTrue(diagnostics["variants"]["random_tiebreak_expected"]["flag"]
                        ["identical_to_primary"])

    def test_output_files_and_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "metrics.json"
            csv_path = lookup.write_outputs(self.result, out)
            loaded = json.loads(out.read_text())
            self.assertEqual(loaded["comparison"], self.result["comparison"])
            with csv_path.open(newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 40)
            self.assertEqual({r["mode"] for r in rows}, {"flag", "msmt"})
            first = rows[0]
            self.assertEqual(first["mode"], "flag")
            self.assertAlmostEqual(float(first["exact"]),
                                   self.result["flag"]["points"][0]["exact"], places=15)
            self.assertEqual(sum(r["within_tolerance"] == "True" for r in rows
                                 if r["mode"] == "flag"), 13)
            self.assertAlmostEqual(float(first["exact"]),
                                   float(first["diagnostic_column_major_exact"]), places=15)
            self.assertAlmostEqual(float(first["exact"]),
                                   float(first["diagnostic_random_tiebreak_expected_exact"]),
                                   places=15)


if __name__ == "__main__":
    unittest.main()
