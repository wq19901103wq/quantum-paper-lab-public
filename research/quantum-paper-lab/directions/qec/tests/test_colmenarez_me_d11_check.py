"""Pure-stdlib tests for the Colmenarez S4 rotated-ME d=11 audit."""

import csv
import hashlib
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import colmenarez_me_d11_check as chk


def synthetic_circuit(p: float) -> str:
    """Minimal X/rotated/ME-like circuit with the expected d=11 counts."""
    data = list(range(121))
    ancillas = list(range(121, 181))
    lines = [
        "RX " + " ".join(map(str, data)),
        f"Z_ERROR({p}) " + " ".join(map(str, data)),
        "R " + " ".join(map(str, ancillas)),
        f"X_ERROR({p}) " + " ".join(map(str, ancillas)),
        "TICK",
    ]
    pairs = [(i, i + 55) for i in range(55)]
    cx_targets = " ".join(f"{a} {b}" for a, b in pairs)
    for _ in range(4):
        lines.append("CX " + cx_targets)
        lines.append(f"DEPOLARIZE2({p}) " + cx_targets)
        lines.append("TICK")
    lines.extend(
        [
            "M " + " ".join(map(str, ancillas)),
            "R " + " ".join(map(str, ancillas)),
            f"X_ERROR({p}) " + " ".join(map(str, ancillas)),
            "MX " + " ".join(map(str, data)),
            "OBSERVABLE_INCLUDE(0) rec[-1]",
            "DETECTOR(0, 0) rec[-1]",
        ]
    )
    return "\n".join(lines) + "\n"


PLOT_MAIN_SYNTHETIC = """import numpy as np
state = "X"
def run(circuit, shots, q):
    sampler = circuit.compile_detector_sampler()
    events, obs = sampler.sample(shots, separate_observables=True)
    model = circuit.detector_error_model(decompose_errors=False)
    decoder = pymatching.Matching.from_detector_error_model(model)
    errors = int(np.sum(decoder.decode_batch(events) != obs))
    pL = errors / shots
    h = q * (1 - q) / np.sqrt(shots)
    return pL, h
"""


class PlotMainParsingTest(unittest.TestCase):
    def test_example_formula_and_markers(self):
        result = chk.parse_plot_main(PLOT_MAIN_SYNTHETIC)
        self.assertEqual(result["formula_primary"], "q*(1-q)/sqrt(N)")
        self.assertFalse(result["postselection_detected"])
        self.assertIn("compile_detector_sampler", result["marker_lines"])
        self.assertIn("decompose_errors=False", result["marker_lines"])
        self.assertIn("separate_observables", result["marker_lines"])
        self.assertTrue(result["all_shots_denominator_lines"])

    def test_wald_and_poisson_formulas(self):
        wald = chk.parse_plot_main("h = np.sqrt(q * (1 - q) / shots)\n")
        self.assertEqual(wald["formula_primary"], "sqrt(q*(1-q)/N)")
        poisson = chk.parse_plot_main("h = math.sqrt(q / shots)\n")
        self.assertEqual(poisson["formula_primary"], "sqrt(q/N)")

    def test_postselection_detection(self):
        text = "keep = events.sum(axis=1) == 0\nshots = int(keep.sum())\n"
        result = chk.parse_plot_main(text)
        self.assertTrue(result["postselection_detected"])
        self.assertTrue(result["postselection_matches"])


class CircuitParsingTest(unittest.TestCase):
    def test_full_expected_structure(self):
        p = chk.EXPECTED_P
        stats = chk.parse_circuit(synthetic_circuit(p), p)
        self.assertEqual(stats["cx_pairs"], 220)
        self.assertEqual(stats["cx_instructions"], 4)
        self.assertEqual(stats["entangling_layers"], 4)
        self.assertEqual(stats["gate_instruction_counts"]["R"], 2)
        self.assertEqual(stats["gate_instruction_counts"]["RX"], 1)
        self.assertEqual(stats["gate_instruction_counts"]["CX"], 4)
        self.assertEqual(stats["gate_instruction_counts"]["DEPOLARIZE2"], 4)
        self.assertEqual(stats["gate_instruction_counts"]["X_ERROR"], 2)
        self.assertEqual(stats["gate_instruction_counts"]["Z_ERROR"], 1)
        self.assertEqual(stats["gate_target_counts"]["R"], 120)
        self.assertEqual(stats["gate_target_counts"]["RX"], 121)
        self.assertEqual(stats["gate_target_counts"]["X_ERROR"], 120)
        self.assertEqual(stats["gate_target_counts"]["Z_ERROR"], 121)
        self.assertEqual(stats["depolarize2_targets"], 440)
        self.assertEqual(stats["depolarize2_pairs"], 220)
        self.assertEqual(stats["measurement_targets"]["MX"], 121)
        self.assertEqual(stats["measurement_targets"]["M_MR_MZ_MRZ"], 60)
        self.assertEqual(stats["noise_after"]["R"]["followed_by"], {"X_ERROR": 2})
        self.assertEqual(stats["noise_after"]["RX"]["followed_by"], {"Z_ERROR": 1})
        self.assertEqual(stats["noise_after"]["CX"]["followed_by"], {"DEPOLARIZE2": 4})
        self.assertTrue(stats["noise_probability_matches_index"])
        self.assertEqual(stats["num_observables"], 1)
        self.assertEqual(stats["detector_lines"], 1)

    def test_wrong_probability_and_layer_reuse(self):
        p = 0.01
        stats = chk.parse_circuit(synthetic_circuit(p), chk.EXPECTED_P)
        self.assertFalse(stats["noise_probability_matches_index"])
        bad = "CX 0 1 1 2\n"
        with self.assertRaises(ValueError):
            chk.parse_circuit(bad, p)

    def test_expected_structure_inference(self):
        inferred = chk.expected_noise_from_structure(11)
        self.assertFalse(inferred["verified_from_archive"])
        self.assertEqual(inferred["CX_pairs"], 220)
        self.assertEqual(inferred["ancilla_qubits"], 60)
        self.assertEqual(inferred["R_targets"], 120)
        self.assertEqual(inferred["RX_targets"], 121)


class ArchiveReadingTest(unittest.TestCase):
    def test_synthetic_zip_direct_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "surface_code_encodings.zip"
            circuit_name = (
                "surface_code_encodings/noisy_circuits/"
                "rotated_surface_code/measurement_encoding/X/L11/"
                "measurement_encoding_X_L11_noisy_p5_.stim"
            )
            with ZipFile(path, "w") as zf:
                zf.writestr("surface_code_encodings/plot_main.py", PLOT_MAIN_SYNTHETIC)
                zf.writestr(circuit_name, synthetic_circuit(chk.EXPECTED_P))
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            result = chk.analyze_archive(path, expected_sha=digest)
            self.assertTrue(result["available"])
            self.assertEqual(result["plot_main"]["formula_primary"], "q*(1-q)/sqrt(N)")
            self.assertEqual(result["circuit"]["cx_pairs"], 220)
            self.assertEqual(result["circuit"]["entangling_layers"], 4)
            self.assertEqual(result["circuit"]["measurement_targets"]["MX"], 121)
            self.assertEqual(result["circuit"]["measurement_targets"]["M_MR_MZ_MRZ"], 60)
            self.assertTrue(result["local_consistency"]["all_match"])
            with self.assertRaises(ValueError):
                chk.analyze_archive(path, expected_sha="0" * 64)

    def test_missing_archive_reported_not_claimed(self):
        result = chk.analyze_archive(Path("/nonexistent/surface_code_encodings.zip"))
        self.assertFalse(result["available"])
        self.assertIn("not present", result["note"])


class EvidenceAndMetricsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = chk.load_evidence()
        cls.archive_missing = chk.analyze_archive(Path("/nonexistent/archive.zip"))
        cls.metrics = chk.build_metrics(cls.evidence, cls.archive_missing)

    def test_counts_and_tolerance(self):
        counts = self.metrics["counts"]
        self.assertEqual(counts["combined_shots"], 55_000_000)
        self.assertEqual(counts["combined_errors"], 167)
        self.assertAlmostEqual(counts["combined_pL"], 167 / 55_000_000)
        self.assertAlmostEqual(counts["delta"], 167 / 55_000_000 - counts["figure"])
        expected_limit = 3 * math.sqrt(
            counts["half_bar"] ** 2
            + counts["figure"] * (1 - counts["figure"]) / 55_000_000
        ) + 0.002 * counts["figure"]
        self.assertAlmostEqual(counts["limit"], expected_limit)
        self.assertEqual(counts["outside"], 1)
        self.assertAlmostEqual(counts["delta_over_limit"], counts["delta"] / counts["limit"])

    def test_error_bar_diagnostics(self):
        bar = self.metrics["error_bar_audit"]["point_diagnostics"]
        self.assertAlmostEqual(bar["wald_implied_N"] / 10_000_000, 1.0, places=3)
        self.assertAlmostEqual(bar["poisson_implied_N"] / 10_000_000, 1.0, places=3)
        self.assertLess(bar["author_example_implied_N"], 100.0)
        self.assertGreater(bar["figure_bar_over_author_example_bar_at_1e7"], 800.0)
        self.assertEqual(bar["nearest_integer_10M"], 14)
        self.assertLess(bar["distance_to_integer_10M"], 0.001)
        whole = bar["whole_figure_362_point_archived_check"]["joint_compatible_points_by_epsilon"]
        self.assertEqual(whole["wald"]["0.0001"], 362)
        self.assertEqual(whole["poisson"]["0.0001"], 336)
        self.assertEqual(whole["author_example"]["0.0001"], 0)

    def test_circuit_audit_marks_gap(self):
        circuit = self.metrics["circuit_audit"]
        self.assertFalse(circuit["direct_zip_verification"])
        self.assertIsNone(circuit["direct_zip_circuit"])
        self.assertIn("not present", circuit["archive_gap"])
        meta = circuit["archived_metadata"]
        self.assertEqual((meta["cx_pairs"], meta["entangling_layers"]), (220, 4))
        self.assertEqual((meta["checks_mx"], meta["checks_z"]), (121, 60))
        self.assertTrue(meta["matches_table1"])
        self.assertTrue(circuit["local_colmenarez_plus_consistency"]["archived_metadata_matches_readout_counts"])

    def test_statistics_and_conclusion(self):
        stats = self.metrics["statistics"]
        self.assertGreater(stats["z_delta_over_binomial_se"], 10.0)
        self.assertGreater(stats["delta_over_figure_half_bar"], 4.0)
        self.assertLess(stats["poisson_upper_tail_obs_ge_167"], 1e-15)
        self.assertAlmostEqual(stats["expected_errors_at_figure_for_combined_shots"], 76.998747, places=4)
        self.assertGreater(stats["original_point_reverse_check"]["prob_original_le_14_at_local_rate"], 0.0)
        self.assertTrue(self.metrics["conclusion"]["bias_persists"])
        self.assertEqual(self.metrics["status"], "partial")


class EndToEndTest(unittest.TestCase):
    def test_main_writes_three_outputs_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            missing = Path(tmp) / "missing.zip"
            code = chk.main(["--output", str(out), "--archive", str(missing)])
            self.assertEqual(code, 0)
            metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
            run = json.loads((out / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(metrics["status"], "partial")
            self.assertEqual(run["status"], "partial")
            self.assertEqual(run["exit_code"], 0)
            self.assertTrue(run["command"])
            self.assertFalse(run["archive"]["available"])
            self.assertEqual(run["sha256"][f"{chk.OUTPUT_REL}/metrics.json"],
                             chk.sha256_path(out / "metrics.json"))
            self.assertEqual(run["sha256"][f"{chk.OUTPUT_REL}/comparison.csv"],
                             chk.sha256_path(out / "comparison.csv"))
            with (out / "comparison.csv").open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                self.assertEqual(reader.fieldnames, list(chk.CSV_FIELDS))
                rows = list(reader)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["outside"], "1")
            self.assertEqual(rows[0]["direct_zip_verification"], "False")


class DeliveredArtifactsTest(unittest.TestCase):
    """The checked-in result files must agree with each other and with run.json."""

    def test_delivered_files_and_hashes(self):
        out = ROOT / chk.OUTPUT_REL
        metrics_path = out / "metrics.json"
        comparison_path = out / "comparison.csv"
        run_path = out / "run.json"
        protocol_path = out / "protocol.md"
        for path in (metrics_path, comparison_path, run_path, protocol_path):
            self.assertTrue(path.is_file(), path)
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        run = json.loads(run_path.read_text(encoding="utf-8"))
        self.assertEqual(metrics["counts"]["combined_errors"], 167)
        self.assertEqual(metrics["counts"]["outside"], 1)
        self.assertIn(run["status"], ("passed", "partial"))
        self.assertEqual(run["exit_code"], 0)
        for key in ("status", "exit_code", "command", "sha256"):
            self.assertIn(key, run)
        self.assertEqual(
            run["sha256"][f"{chk.OUTPUT_REL}/metrics.json"],
            chk.sha256_path(metrics_path),
        )
        self.assertEqual(
            run["sha256"][f"{chk.OUTPUT_REL}/comparison.csv"],
            chk.sha256_path(comparison_path),
        )
        self.assertEqual(
            run["sha256"][f"{chk.OUTPUT_REL}/protocol.md"],
            chk.sha256_path(protocol_path),
        )
        if run["status"] == "partial":
            self.assertFalse(metrics["circuit_audit"]["direct_zip_verification"])


if __name__ == "__main__":
    unittest.main()
