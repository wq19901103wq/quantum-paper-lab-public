"""Independent checks for the Fig. 6-10 archived variance comparison script.

Pure Python standard library.  Some tests use the two archived metrics.json
files (JSON only, no optical/CMOS dependency); the scaling math is exercised
with synthetic small samples.
"""
from pathlib import Path
import contextlib
import csv
import io
import json
import math
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_variance as dv

ROOT = Path(__file__).resolve().parents[1]
DETECTION_METRICS = ROOT / "results/author-detection-full-20261102/metrics.json"
PHASE_METRICS = ROOT / "results/author-phase-detection-full-20261102/metrics.json"


def _record(algorithm, exposure_ms, empty_mean, empty_var,
            occupied_mean, occupied_var, seed=0):
    return {
        "algorithm": algorithm,
        "exposure_ms": exposure_ms,
        "fp": 10 + seed,
        "fn": 5 + seed,
        "empty_sites": 80000 - seed,
        "occupied_sites": 80000 + seed,
        "empty_mean": empty_mean,
        "empty_var": empty_var,
        "occupied_mean": occupied_mean,
        "occupied_var": occupied_var,
        "threshold": 0.0,
        "error_rate": 0.0,
        "false_positive_rate": 0.0,
        "false_negative_rate": 0.0,
    }


def _full_archive(delta_e_per_s=2881.0, gain=0.5, var_base=100.0):
    """Synthetic archive: occupied-empty difference scales linearly with time."""
    detection, phase = [], []
    for exposure in dv.EXPOSURES_MS:
        t = exposure / 1000.0
        delta = delta_e_per_s * t / gain          # ADU mean difference
        empty_mean = 100.0
        occupied_mean = empty_mean + delta
        for algorithm in ("roi", "wiener10", "rl2", "rl3", "rl4",
                          "sr_npr", "gn_paper", "gn_camera"):
            detection.append(_record(
                algorithm, exposure, empty_mean,
                var_base / gain ** 2,
                occupied_mean, var_base / gain ** 2 + t * 20))
        phase.append(_record("sr_phase", exposure, 50.0,
                             var_base / gain ** 2,
                             50.0 + delta, var_base / gain ** 2 + t * 20))
        phase.append(_record("sr_npr", exposure, empty_mean,
                             var_base / gain ** 2,
                             occupied_mean, var_base / gain ** 2 + t * 20))
    return detection, phase


def _reference_rows(paper=1000.0, tolerance=50.0):
    rows = []
    for method in dv.METHODS:
        figure = dv.EXPECTED_FIGURE[method]
        for kind in dv.KINDS:
            for exposure in dv.EXPOSURES_MS:
                rows.append({
                    "figure": figure,
                    "method": method,
                    "kind": kind,
                    "exposure_ms": exposure,
                    "paper": paper,
                    "tolerance": tolerance,
                })
    return rows


def _write_reference(rows, path):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=dv.HEADERS,
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def _make_reference_path(directory, rows=None):
    return _write_reference(rows if rows is not None else _reference_rows(),
                            Path(directory) / "reference.csv")


class LoadReferenceTests(unittest.TestCase):
    def test_default_reference_is_192_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = _make_reference_path(directory)
            refs = dv.load_reference(path)
        self.assertEqual(len(refs), 192)
        keys = {(r["figure"], r["method"], r["kind"], r["exposure_ms"])
                for r in refs}
        expected = {(dv.EXPECTED_FIGURE[m], m, k, e)
                    for m in dv.METHODS for k in dv.KINDS
                    for e in dv.EXPOSURES_MS}
        self.assertEqual(keys, expected)
        for ref in refs:
            self.assertGreater(ref["paper"], 0)
            self.assertGreaterEqual(ref["tolerance"], 0)

    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _reference_rows()
            _write_reference(rows + [rows[0]], Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                dv.load_reference(Path(directory) / "ref.csv")

    def test_wrong_figure_role_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _reference_rows()
            rows[0]["figure"] = 10          # roi belongs to figure 6
            _write_reference(rows, Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "expects figure"):
                dv.load_reference(Path(directory) / "ref.csv")

    def test_bad_kind_method_and_value_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _reference_rows()
            rows[0] = dict(rows[0], kind="maybe")
            _write_reference(rows, Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "kind"):
                dv.load_reference(Path(directory) / "ref.csv")
            rows[0] = dict(rows[0], kind="empty", method="notamethod")
            _write_reference(rows, Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "method"):
                dv.load_reference(Path(directory) / "ref.csv")
            rows[0] = dict(rows[0], method="roi", paper="nan")
            _write_reference(rows, Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "paper"):
                dv.load_reference(Path(directory) / "ref.csv")

    def test_missing_column_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ref.csv"
            rows = _reference_rows()
            # Write a CSV whose header lacks the tolerance column entirely.
            without = [h for h in dv.HEADERS if h != "tolerance"]
            with path.open("w", newline="", encoding="utf8") as stream:
                writer = csv.DictWriter(stream, fieldnames=without,
                                        lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    writer.writerow({k: v for k, v in row.items()
                                     if k != "tolerance"})
            with self.assertRaisesRegex(ValueError, "column"):
                dv.load_reference(path)

    def test_partial_count_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _reference_rows()
            _write_reference(rows[:-1], Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "expected"):
                dv.load_reference(Path(directory) / "ref.csv")


class ScalingTests(unittest.TestCase):
    def test_origin_slope_and_gain_equation(self):
        # delta_ADU = (2881/g)*t with g = 0.5 e-/ADU gives gain_eq back.
        detection, phase = _full_archive(delta_e_per_s=2881.0, gain=0.5)
        variants = dv.gather_variants(detection, phase)
        model = dv.compute_variant_model(variants["roi"])
        self.assertAlmostEqual(model["slope_b"], 2881.0 / 0.5, places=6)
        self.assertAlmostEqual(model["gain_eq"], 0.5, places=6)
        self.assertAlmostEqual(model["main_factor"], 0.25, places=6)

    def test_gn_sensitivity_uses_direct_gain(self):
        detection, phase = _full_archive()
        variants = dv.gather_variants(detection, phase)
        for variant in ("gn_paper", "gn_camera"):
            model = dv.compute_variant_model(variants[variant])
            for exposure in dv.EXPOSURES_MS:
                self.assertEqual(model["sensitivities"][exposure],
                                 dv.GAIN_E_PER_ADU ** 2)

    def test_nongn_sensitivity_uses_per_exposure_delta(self):
        detection, phase = _full_archive(delta_e_per_s=2881.0, gain=0.5)
        variants = dv.gather_variants(detection, phase)
        model = dv.compute_variant_model(variants["roi"])
        for exposure in dv.EXPOSURES_MS:
            delta = model["deltas"][exposure]
            self.assertAlmostEqual(
                model["sensitivities"][exposure],
                (dv.PE_PER_MS * exposure / delta) ** 2)
            # With a perfectly linear archive this equals the main factor.
            self.assertAlmostEqual(model["sensitivities"][exposure],
                                   model["main_factor"], places=6)

    def test_non_positive_delta_rejected(self):
        detection, phase = _full_archive()
        detection.append(_record("roi", 80, 500.0, 1.0, 500.0, 1.0, seed=3))
        variants = dv.gather_variants(detection, phase)
        with self.assertRaisesRegex(ValueError, "non-positive"):
            dv.compute_variant_model(variants["roi"])

    def test_missing_exposure_rejected(self):
        detection, phase = _full_archive()
        detection = [r for r in detection
                     if not (r["algorithm"] == "roi" and r["exposure_ms"] == 80)]
        with self.assertRaisesRegex(ValueError, "missing exposures"):
            dv.gather_variants(detection, phase)


class WithinTests(unittest.TestCase):
    def test_half_width_boundary(self):
        self.assertTrue(dv.within_half_width(50.0, 50.0, 0.0))
        self.assertTrue(dv.within_half_width(50.0, 49.0, 1.0))
        self.assertFalse(dv.within_half_width(50.0, 48.0, 1.0))
        self.assertTrue(dv.within_half_width(50.0, 51.0, 1.0))

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            dv.within_half_width(None, 1.0, 1.0)
        with self.assertRaises(ValueError):
            dv.within_half_width(-1.0, 1.0, 1.0)
        with self.assertRaises(ValueError):
            dv.within_half_width(1.0, 1.0, -1.0)
        with self.assertRaises(ValueError):
            dv.within_half_width(float("nan"), 1.0, 1.0)
        with self.assertRaises(ValueError):
            dv.within_half_width(1.0, -1.0, 1.0)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.detection = json.loads(DETECTION_METRICS.read_text(encoding="utf8"))
        cls.phase = json.loads(PHASE_METRICS.read_text(encoding="utf8"))
        cls.detection_records = cls.detection["records"]
        cls.phase_records = cls.phase["records"]

    def test_archives_are_false_paper_reproduced(self):
        self.assertIs(self.detection["paper_reproduced"], False)
        self.assertIs(self.phase["paper_reproduced"], False)

    def test_archived_variant_coverage(self):
        variants = dv.gather_variants(self.detection_records,
                                      self.phase_records)
        self.assertEqual(sorted(variants),
                         ["gn_camera", "gn_paper", "rl2", "rl3", "rl4", "roi",
                          "sr_npr", "sr_phase", "wiener10"])
        for variant, info in variants.items():
            self.assertEqual(sorted(info["records"]), sorted(dv.EXPOSURES_MS),
                             variant)
            self.assertEqual(info["source"], dv.VARIANT_SOURCE[variant])
            self.assertEqual(variant.startswith("gn"), info["is_gn"])

    def test_sr_npr_review_identical(self):
        review = dv.review_sr_npr(self.detection_records, self.phase_records)
        self.assertTrue(review["identical"])
        self.assertEqual(len(review["compared_exposures"]), 12)
        self.assertEqual(review["missing_in_first"], [])
        self.assertEqual(review["missing_in_second"], [])
        self.assertEqual(review["max_abs_diff"]["empty_var"], 0)

    def test_gn_direct_gain_variance_consistent(self):
        variants = dv.gather_variants(self.detection_records,
                                      self.phase_records)
        report = dv.verify_gn_direct_variance(variants)
        self.assertTrue(report["gn_paper"]["consistent"])
        self.assertTrue(report["gn_camera"]["consistent"])


class BuildTests(unittest.TestCase):
    def test_gn_expands_to_two_variants_and_216_rows(self):
        detection, phase = _full_archive()
        variants = dv.gather_variants(detection, phase)
        models = {v: dv.compute_variant_model(info)
                  for v, info in variants.items()}
        with tempfile.TemporaryDirectory() as directory:
            reference = dv.load_reference(_make_reference_path(directory))
            rows, curves = dv.build_rows(reference, models)
        self.assertEqual(len(rows), 216)
        gn_rows = [r for r in rows if r["method"] == "gn"]
        self.assertEqual(len(gn_rows), 48)
        self.assertEqual({r["variant"] for r in gn_rows},
                         {"gn_paper", "gn_camera"})
        self.assertEqual(len(curves), 18)          # 9 variants x 2 kinds
        for cell in curves.values():
            self.assertEqual(cell["compared"], 12)

    def test_all_variants_compared(self):
        detection, phase = _full_archive()
        variants = dv.gather_variants(detection, phase)
        models = {v: dv.compute_variant_model(info)
                  for v, info in variants.items()}
        with tempfile.TemporaryDirectory() as directory:
            reference = dv.load_reference(_make_reference_path(directory))
            rows, _ = dv.build_rows(reference, models)
        self.assertFalse(any(r["local_missing"] for r in rows))
        self.assertTrue(all(r["within_half_width"] is False for r in rows))


class MainTests(unittest.TestCase):
    def test_main_writes_metrics_and_csv_with_real_archives(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_path = _make_reference_path(root)
            out = root / "variance-replay" / "metrics.json"
            with contextlib.redirect_stdout(io.StringIO()):
                dv.main(["--output", str(out),
                         "--reference", str(reference_path)])
            self.assertTrue(out.exists())
            csv_path = out.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            payload = json.loads(out.read_text(encoding="utf8"))
            self.assertIs(payload["paper_reproduced"], False)
            self.assertEqual(payload["record_count"], 216)
            self.assertEqual(len(payload["curves"]), 18)
            self.assertEqual(len(payload["missing_configurations"]), 4)
            self.assertTrue(payload["sr_npr_review"]["identical"])
            self.assertTrue(
                payload["verification"]["gn_direct_gain_variance"]["gn_paper"]
                ["consistent"])
            # Every curve compares all 12 archived exposures.
            for curve in payload["curves"].values():
                self.assertEqual(curve["compared"], 12)
                self.assertIn(curve["within_half_width"], range(0, 13))
            # Per-variant origin slopes are finite and positive.
            for variant, info in payload["variants"].items():
                self.assertGreater(info["slope_b"], 0)
                self.assertEqual(
                    sorted(int(exposure) for exposure in info["deltas"]),
                    sorted(dv.EXPOSURES_MS))
            with csv_path.open(encoding="utf8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 216)
            self.assertEqual(len(rows[0]), 23)
            for row in rows:
                for key in ("main_var", "main_diff", "sensitivity_var", "per_exposure_var",
                            "paper_var", "tolerance"):
                    self.assertNotIn(row[key].lower(),
                                     ("nan", "inf", "-inf"), row)

    def test_comparison_csv_is_utf8_lf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_path = _make_reference_path(root)
            out = root / "variance" / "metrics.json"
            with contextlib.redirect_stdout(io.StringIO()):
                dv.main(["--output", str(out),
                         "--reference", str(reference_path)])
            content = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", content)
            self.assertTrue(content.endswith(b"\n"))

    def test_reference_required(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "metrics.json"
            with self.assertRaises(SystemExit):
                dv.main(["--output", str(out)])

    def test_output_must_differ_from_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_path = _make_reference_path(root)
            out = PHASE_METRICS          # an input file, must be rejected
            with self.assertRaises(SystemExit):
                dv.main(["--output", str(out),
                         "--reference", str(reference_path)])


if __name__ == "__main__":
    unittest.main(verbosity=2)