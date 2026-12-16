import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "atomflow_100mhz_cycles", ROOT / "scripts/atomflow_100mhz_cycles.py"
)
a = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(a)


class AtomFlowCycleModelTests(unittest.TestCase):
    def setUp(self):
        self.data = a.evaluate()
        self.base = self.data["source_determinable"]["base_16x16_paper22"]

    def test_parameters_and_stage_bounds(self):
        p = self.base["parameters"]
        self.assertEqual(
            (p["N_sites"], p["Z_zone_sites"], p["A_atoms"], p["T_targets"]),
            (256, 256, 125, 96),
        )
        self.assertEqual((p["M_moves"], p["I_low"], p["I_high"]), (22, 16, 32))
        self.assertEqual(p["total_beats"], 110)
        s = self.base["stages"]
        self.assertEqual((s["controller_prefix"]["lower"], s["controller_prefix"]["upper"]), (1024, 1024))
        self.assertEqual((s["S0_classification"]["lower"], s["S0_classification"]["upper"]), (256, 3477))
        self.assertEqual(s["S0_classification"]["two_port_partition_upper"], 1977)
        self.assertEqual((s["S1_corridor_clearing"]["lower"], s["S1_corridor_clearing"]["upper"]), (256, 1216))
        self.assertEqual(s["S1_corridor_clearing"]["central"], 416)
        self.assertEqual((s["S2_channel_sorting"]["lower"], s["S2_channel_sorting"]["upper"]), (221, 692))
        self.assertEqual(s["S3_deficiency_resolution"]["skipped"], 0)
        self.assertEqual(s["S3_deficiency_resolution"]["invoked_lower"], 476)
        self.assertEqual(s["S3_deficiency_resolution"]["invoked_upper"], 44480)
        self.assertEqual((s["move_encoder_stream"]["lower"], s["move_encoder_stream"]["upper"]), (110, 1518))

    def test_totals_are_consistent_sums(self):
        s = self.base["stages"]
        lo = sum([
            s["controller_prefix"]["lower"],
            s["S0_classification"]["lower"],
            s["S1_corridor_clearing"]["lower"],
            s["S2_channel_sorting"]["lower"],
            0,
            s["move_encoder_stream"]["lower"],
        ])
        up_skip = sum([
            s["controller_prefix"]["upper"],
            s["S0_classification"]["upper"],
            s["S1_corridor_clearing"]["upper"],
            s["S2_channel_sorting"]["upper"],
            0,
            s["move_encoder_stream"]["upper"],
        ])
        up_invoked = up_skip + s["S3_deficiency_resolution"]["invoked_upper"]
        total = self.base["total"]
        self.assertEqual((total["lower"], total["upper_s3_skipped"], total["upper_s3_invoked"]), (lo, up_skip, up_invoked))
        self.assertEqual((lo, up_skip, up_invoked), (1867, 7927, 52407))
        self.assertLess(lo, up_skip)
        self.assertLess(up_skip, up_invoked)
        self.assertEqual(self.base["first_packet"]["before_s3_lower"], 1541)
        self.assertEqual(self.base["first_packet"]["before_s3_upper"], 5786)
        self.assertEqual(self.base["first_packet"]["absolute_upper"], 50958)

    def test_paper_comparison_and_diagnosis(self):
        c = self.data["comparison_to_paper"]
        self.assertEqual(c["paper_image_cycles"] + c["paper_interface_cycles"] + c["paper_rearrangement_cycles"], 2_530_000)
        self.assertEqual(c["first_packet_residual_after_image_interface_cycles"], 100_000)
        self.assertEqual(c["source_total_lower_cycles"], 1867)
        self.assertEqual(c["source_total_upper_s3_invoked_cycles"], 52407)
        self.assertEqual(c["paper_minus_source_upper_cycles"], 2_230_000 - 52407)
        self.assertGreater(c["paper_over_source_upper"], 40.0)
        self.assertLess(c["paper_over_source_upper"], 45.0)
        self.assertLess(c["source_upper_pct_of_paper_rearrangement"], 3.0)
        self.assertTrue(c["first_packet_source_upper_below_residual"])
        self.assertEqual(c["first_packet_gap_after_image_interface_cycles"], 94_214)
        self.assertEqual(c["repo_26_source_total_upper_s3_invoked_cycles"], 52811)
        self.assertEqual(c["repo_grid_16x32_26_source_total_upper_s3_invoked_cycles"], 56651)
        d = self.data["diagnosis"]
        self.assertEqual(d["gap_cycles"], 2_177_593)
        t = d["hypothesis_thresholds"]
        self.assertAlmostEqual(t["full_grid_rescan_every_move_cycles_per_site"], 2_177_593 / (22 * 256))
        self.assertAlmostEqual(t["fixed_256x256_capacity_scans"], 2_177_593 / 65536)
        self.assertAlmostEqual(t["stream_cycles_per_packet_paper22"], 2_177_593 / 22)
        self.assertIn("DDR write-back", " ".join(d["unsupported_explanations"]))
        self.assertTrue(d["blocked_checks"])

    def test_sensitivity_move_counts(self):
        repo = self.data["source_determinable"]["sensitivities"]["repo_26_moves"]
        self.assertEqual(repo["parameters"]["M_moves"], 26)
        self.assertEqual(repo["parameters"]["total_beats"], 130)
        self.assertEqual(repo["stages"]["move_encoder_stream"]["lower"], 130)
        self.assertEqual(repo["stages"]["move_encoder_stream"]["upper"], 26 * 69)
        grid = self.data["source_determinable"]["sensitivities"]["repo_grid_16x32_26_moves"]
        self.assertEqual(grid["parameters"]["N_sites"], 512)
        self.assertEqual(grid["parameters"]["Z_zone_sites"], 256)
        self.assertGreater(grid["total"]["upper_s3_invoked"], repo["total"]["upper_s3_invoked"])

    def test_outputs_are_deterministic_and_utf8_lf(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metrics.json"
            data = a.write(path)
            first = path.read_bytes()
            csv_first = path.with_name("comparison.csv").read_bytes()
            a.write(path)
            self.assertEqual(first, path.read_bytes())
            self.assertEqual(csv_first, path.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first + csv_first)
            self.assertEqual(json.loads(first), data)
            with path.with_name("comparison.csv").open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), len(a.comparison_rows(data)))
            self.assertEqual(list(rows[0].keys()), a.CSV_FIELDS)
            self.assertEqual(rows[0]["item"], "controller_prefix")
            total_row = next(r for r in rows if r["item"] == "total_source_s3_invoked")
            self.assertEqual(total_row["upper_cycles"], "52407")
            self.assertEqual(total_row["paper_over_upper"], str(2230000 / 52407))
            for row in rows:
                self.assertNotIn(str(Path(temp)), json.dumps(row))

    def test_protocol_and_comparison_doc_links_preserved(self):
        protocol = ROOT / "results/atomflow-100mhz-cycles-20261217/protocol.md"
        text = protocol.read_text(encoding="utf-8")
        for needle in ("2,230,000", "400,000", "S0", "S1", "S2", "S3", "II=2", "HLS"):
            self.assertIn(needle, text)
        comparison = (ROOT / "ATOMFLOW_COMPARISON.md").read_text(encoding="utf-8")
        self.assertIn("results/atomflow-cpu-compatible-20261102/testbench.log", comparison)
        self.assertIn("results/atomflow-100mhz-cycles-20261217/protocol.md", comparison)
        self.assertIn("results/atomflow-100mhz-cycles-20261217/metrics.json", comparison)


if __name__ == "__main__":
    unittest.main()
