"""Tests for scripts/ed8a_rounds.py.

Pure-function and error-check tests use only the standard library. The small
Stim + PyMatching sampling tests are skipped when those packages are absent;
they are meant to run in the qec environment (Stim 1.16.0, PyMatching 2.4.0).
"""
import csv
import hashlib
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ed8a_rounds import (
    GRID_DISTANCES,
    GRID_ROUNDS,
    SEED_BASE,
    SETTINGS,
    assemble_metrics,
    circuit_sha256_text,
    decrease,
    lepr,
    load_tracked_hashes,
    paper_decrease_range,
    ratio_stats,
    sample_point,
    seed_for,
    summarize,
    wilson,
    write_comparison_csv,
)

READINGS_FIXTURE = {
    "series": [
        {"distance": 3, "next_distance": 5,
         "ratio_reading_ranges": {"4": [1.95, 2.05], "20": [2.02, 2.10]}},
        {"distance": 5, "next_distance": 7,
         "ratio_reading_ranges": {"4": [1.95, 2.05], "20": [1.67, 1.75]}},
        {"distance": 7, "next_distance": 9,
         "ratio_reading_ranges": {"4": [1.95, 2.05], "20": [1.59, 1.67]}},
    ]
}


def fixture_rows():
    """Synthetic but valid 20-point records shaped like a run_grid record.

    Each setting has positive integer errors so LEPR/divides are well defined.
    """
    rows = []
    for d in GRID_DISTANCES:
        for n in GRID_ROUNDS:
            shots = 200_000
            std = 1000 + 10 * d + n
            und = std + 80
            rows.append(dict(
                distance=d, rounds=n, shots=shots, seed=seed_for(d, n),
                circuit_sha256="0" * 64, num_detectors=1, num_observables=1,
                standard=summarize(std, shots, n),
                undecomposed=summarize(und, shots, n),
                pairwise=dict(changed_predictions=12, only_standard=3,
                              only_undecomposed=4, both_errors=5),
                sampling_summary=dict(shots=shots, batch=10_000, seed=seed_for(d, n),
                                      detector_sha256="a" * 64, observable_sha256="b" * 64)))
    return rows


def _sampling_available():
    try:
        import numpy  # noqa: F401
        import pymatching  # noqa: F401
        import stim  # noqa: F401
        return True
    except Exception:
        return False


class ED8aRoundsPureTests(unittest.TestCase):

    def test_seed_for(self):
        self.assertEqual(seed_for(3, 4), SEED_BASE + 304)
        self.assertEqual(seed_for(9, 20), SEED_BASE + 920)

    def test_lepr_inverts_parity_accumulation(self):
        for n in (1, 4, 20):
            epsilon = 0.01
            p = (1 - (1 - 2 * epsilon) ** n) / 2
            self.assertAlmostEqual(lepr(p, n), epsilon, places=12)

    def test_lepr_rounds_one_is_probability(self):
        self.assertEqual(lepr(0.01, 1), 0.01)

    def test_lepr_range_enforced(self):
        with self.assertRaises(ValueError):
            lepr(0.5, 4)
        with self.assertRaises(ValueError):
            lepr(-0.1, 4)

    def test_wilson_bounds_and_zeros(self):
        lo, hi = wilson(50, 100)
        self.assertGreater(lo, 0.40)
        self.assertLess(hi, 0.60)
        lo0, hi0 = wilson(0, 100)
        self.assertGreaterEqual(lo0, 0.0)
        self.assertLess(lo0, 1e-9)
        self.assertGreater(hi0, 0.0)
        lo1, hi1 = wilson(100, 100)
        self.assertLess(lo1, 1.0)
        self.assertEqual(hi1, 1.0)

    def test_wilson_type_and_range_errors(self):
        for bad in (2.0, True, "3", None):
            with self.assertRaises(ValueError):
                wilson(bad, 100)
        with self.assertRaises(ValueError):
            wilson(101, 100)
        with self.assertRaises(ValueError):
            wilson(-1, 100)
        with self.assertRaises(ValueError):
            wilson(50, 0)

    def test_summarize_requires_int_counts(self):
        with self.assertRaises(ValueError):
            summarize(1.5, 100, 4)
        s = summarize(25, 100, 4)
        self.assertEqual(s["errors"], 25)
        self.assertEqual(s["logical_error_probability"], 0.25)
        self.assertTrue(0 < s["lepr"] < 0.25)
        self.assertTrue(s["lepr_wilson95"][0] < s["lepr"] < s["lepr_wilson95"][1])

    def test_ratio_stats_rounds_one_gives_exact_count_ratio(self):
        a = dict(errors=2000, shots=200_000, rounds=1)
        b = dict(errors=500, shots=200_000, rounds=1)
        rs = ratio_stats(a, b)
        self.assertAlmostEqual(rs["ratio"], 4.0, places=12)
        self.assertLess(rs["lower"], rs["ratio"])
        self.assertGreater(rs["upper"], rs["ratio"])
        self.assertGreater(rs["standard_error"], 0.0)

    def test_ratio_stats_interval_narrows_with_more_shots(self):
        small = ratio_stats(dict(errors=1000, shots=100_000, rounds=4),
                            dict(errors=250, shots=100_000, rounds=4))
        large = ratio_stats(dict(errors=10000, shots=1_000_000, rounds=4),
                            dict(errors=2500, shots=1_000_000, rounds=4))
        self.assertAlmostEqual(small["ratio"], large["ratio"], places=6)
        self.assertLess(large["standard_error"], small["standard_error"])

    def test_decrease_known(self):
        r4 = dict(ratio=2.0, standard_error=0.05)
        r20 = dict(ratio=1.7, standard_error=0.06)
        dec = decrease(r4, r20)
        self.assertAlmostEqual(dec["value"], 0.15)
        expected_se = 0.85 * math.hypot(0.06 / 1.7, 0.05 / 2.0)
        self.assertAlmostEqual(dec["standard_error"], expected_se)
        self.assertLess(dec["lower"], dec["value"])
        self.assertGreater(dec["upper"], dec["value"])

    def test_paper_decrease_range_matches_figure_readings(self):
        lo, hi = paper_decrease_range([1.95, 2.05], [2.02, 2.10])
        self.assertAlmostEqual(lo, 1 - 2.10 / 1.95, places=12)
        self.assertAlmostEqual(hi, 1 - 2.02 / 2.05, places=12)
        self.assertLess(lo, 0.0)
        self.assertGreater(hi, 0.0)
        self.assertLess(lo, hi)

    def test_circuit_sha256_text_strips_single_newline(self):
        body = "R 0\nH 0"
        expected = hashlib.sha256(body.encode()).hexdigest()
        self.assertEqual(circuit_sha256_text(body), expected)
        self.assertEqual(circuit_sha256_text(body + "\n"), expected)
        self.assertNotEqual(circuit_sha256_text(body + "\n"),
                            hashlib.sha256((body + "\n").encode()).hexdigest())

    def test_load_tracked_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "records.jsonl"
            path.write_text(
                json.dumps({"distance": 3, "rounds": 4, "circuit_sha256": "abc"}) + "\n" +
                json.dumps({"distance": 5, "rounds": 8, "circuit_sha256": "def"}) + "\n")
            self.assertEqual(load_tracked_hashes(path), {(3, 4): "abc", (5, 8): "def"})
        with self.assertRaises(FileNotFoundError):
            load_tracked_hashes(Path("does-not-exist.jsonl"))

    def test_load_tracked_hashes_skips_rows_without_hash(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "records.jsonl"
            path.write_text(json.dumps({"distance": 3, "rounds": 4}) + "\n")
            self.assertEqual(load_tracked_hashes(path), {})

    def test_assemble_metrics_shapes_and_fields(self):
        rows = fixture_rows()
        metrics = assemble_metrics(
            rows, READINGS_FIXTURE, distances=GRID_DISTANCES, rounds_list=GRID_ROUNDS,
            shots=200_000, batch=10_000, seed_base=SEED_BASE,
            circuits_dir=Path("circuits"), records_path=Path("records.jsonl"),
            readings_source=Path("readings.json"))
        self.assertEqual(len(metrics["records"]), 20)
        self.assertEqual(len(metrics["ratios"]), 3 * len(GRID_ROUNDS))  # 15
        self.assertEqual(len(metrics["decrease_4_to_20"]), 3)
        self.assertEqual(len(metrics["max_decrease_over_sampled_rounds"]), 3 * len(SETTINGS))
        self.assertEqual(metrics["total_shots"], 20 * 200_000)
        self.assertFalse(metrics["paper_reproduced"])
        self.assertEqual(metrics["grid"]["shots"], 200_000)
        self.assertEqual(metrics["grid"]["batch"], 10_000)
        self.assertEqual(metrics["paper_readings"]["series"][0]["distance"], 3)
        for pair in metrics["decrease_4_to_20"]:
            self.assertEqual(len(pair["paper_decrease_reading_range"]), 2)
            for setting in SETTINGS:
                self.assertIn(setting, pair)
                self.assertIn(setting, pair["local_vs_paper"])
        for item in metrics["max_decrease_over_sampled_rounds"]:
            self.assertTrue(item["rounds_at_max"])
            self.assertLess(item["max_decrease_approx95"][0], item["max_decrease_approx95"][1])

    def test_write_comparison_csv_uses_lf(self):
        metrics = assemble_metrics(
            fixture_rows(), READINGS_FIXTURE, distances=GRID_DISTANCES,
            rounds_list=GRID_ROUNDS, shots=200_000, batch=10_000, seed_base=SEED_BASE,
            circuits_dir=Path("circuits"), records_path=Path("records.jsonl"),
            readings_source=Path("readings.json"))
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "comparison.csv"
            write_comparison_csv(path, metrics)
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw)
            with path.open(newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0][0], "record_type")
            expected = {"point", "point_pairwise", "ratio", "decrease",
                        "paper_decrease", "max_decrease"}
            self.assertTrue(expected <= {r[0] for r in rows[1:]})


@unittest.skipUnless(_sampling_available(), "requires numpy/stim/pymatching")
class ED8aRoundsSamplingTests(unittest.TestCase):

    @staticmethod
    def _write_small_circuit(td):
        import stim
        code = stim.Circuit.generated(
            "repetition_code:memory", distance=3, rounds=4,
            before_round_data_depolarization=0.01,
            before_measure_flip_probability=0.01,
            after_clifford_depolarization=0.01)
        path = Path(td) / "d3-r4.stim"
        path.write_text(str(code) + "\n")
        tracked = hashlib.sha256(str(code).encode()).hexdigest()
        return path, tracked

    def test_sample_point_deterministic_and_pairwise_consistent(self):
        with tempfile.TemporaryDirectory() as td:
            path, tracked = self._write_small_circuit(td)
            a = sample_point(path, 3, 4, shots=500, batch=100,
                             seed=SEED_BASE + 304, tracked_sha256=tracked)
            b = sample_point(path, 3, 4, shots=500, batch=100,
                             seed=SEED_BASE + 304, tracked_sha256=tracked)
            self.assertEqual(a, b)
            self.assertEqual(a["sampling_summary"]["detector_sha256"],
                             b["sampling_summary"]["detector_sha256"])
            self.assertEqual(a["standard_errors"], a["only_standard"] + a["both_errors"])
            self.assertEqual(a["undecomposed_errors"],
                             a["only_undecomposed"] + a["both_errors"])
            self.assertGreaterEqual(a["changed_predictions"],
                                    a["only_standard"] + a["only_undecomposed"])
            self.assertLessEqual(a["only_standard"] + a["only_undecomposed"]
                                 + a["both_errors"], 500)
            self.assertGreaterEqual(a["num_detectors"], 1)
            self.assertEqual(a["num_observables"], 1)

    def test_sample_point_rejects_tracked_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            path, _ = self._write_small_circuit(td)
            with self.assertRaises(ValueError):
                sample_point(path, 3, 4, shots=10, batch=10, seed=1,
                             tracked_sha256="0" * 64)


if __name__ == "__main__":
    unittest.main()