"""Independent checks for the Fig. 11ab archived-results comparison script.

Pure Python standard library.  Some tests use the two archived metrics.json
files (JSON only, no optical/CMOS dependency); the comparison math is exercised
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
import detection_fig11 as d11

ROOT = Path(__file__).resolve().parents[1]
DETECTION_METRICS = ROOT / "results/author-detection-full-20261102/metrics.json"
PHASE_METRICS = ROOT / "results/author-phase-detection-full-20261102/metrics.json"


def _record(algorithm, exposure_ms, fp, fn, empty, occupied):
    return {
        "algorithm": algorithm,
        "exposure_ms": exposure_ms,
        "fp": fp,
        "fn": fn,
        "empty_sites": empty,
        "occupied_sites": occupied,
        "false_positive_rate": fp / empty,
        "false_negative_rate": fn / occupied,
        "threshold": 0.0,
        "error_rate": (fp + fn) / (empty + occupied),
    }


def _reference_rows():
    rows = []
    for exposure in (5, 10, 20):
        for method in ("GNS", "ROI", "RL", "SR", "Wiener"):
            for kind in ("FP", "FN"):
                rows.append({
                    "kind": kind,
                    "method": method,
                    "exposure_ms": exposure,
                    "x_pt": exposure * d11.PT_PER_MS,
                    "y_pt": 3 * 28.2487,          # error 1e-3
                    "pt_per_decade": 28.2487,
                })
    return rows


def _write_reference(rows, path):
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=d11.HEADERS,
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


class PaperErrorTests(unittest.TestCase):
    def test_published_grid(self):
        refs = d11.load_reference(ROOT / "results/detection-fig11-20261215/reference.csv")
        self.assertEqual({(r["kind"], r["method"], r["exposure_ms"]) for r in refs},
                         {(k, m, t) for k in d11.KINDS for m in d11.PAPER_METHODS
                          for t in range(5, 41, 5)})
        for r in refs:
            self.assertLess(abs(r["x_pt"] * 120 / 194.2734375 -
                                r["exposure_ms"] * 2.881), 0.02)

    def test_duplicate_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _reference_rows()
            p = _write_reference(rows + [rows[0]], Path(directory) / "ref.csv")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                d11.load_reference(p)

    def test_paper_error_formula(self):
        # error = 10**(-y_pt/pt_per_decade); y_pt = pt_per_decade => 1e-1.
        self.assertEqual(d11.paper_error_from_reference(
            {"y_pt": 28.2487, "pt_per_decade": 28.2487}), 0.1)
        self.assertAlmostEqual(d11.paper_error_from_reference(
            {"y_pt": 3 * 28.2487, "pt_per_decade": 28.2487}), 1e-3)
        self.assertEqual(d11.paper_error_from_reference(
            {"y_pt": 0.0, "pt_per_decade": 28.2487}), 1.0)

    def test_load_reference_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reference.csv"
            _write_reference(_reference_rows(), path)
            loaded = d11.load_reference(path)
            self.assertEqual(len(loaded), len(_reference_rows()))
            self.assertEqual(loaded[0]["paper_error"], 1e-3)
            self.assertEqual(loaded[0]["method"], "GNS")
            kinds = {r["kind"] for r in loaded}
            methods = {r["method"] for r in loaded}
            self.assertEqual(kinds, {"FP", "FN"})
            self.assertEqual(methods, {"GNS", "ROI", "RL", "SR", "Wiener"})

    def test_load_reference_rejects_bad_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reference.csv"
            rows = _reference_rows()
            rows[0] = dict(rows[0], kind="Maybe")
            _write_reference(rows, path)
            with self.assertRaises(ValueError):
                d11.load_reference(path)
            rows[0] = dict(rows[0], kind="FP", method="NotAMethod")
            _write_reference(rows, path)
            with self.assertRaises(ValueError):
                d11.load_reference(path)
            rows[0] = dict(rows[0], method="GNS", y_pt="not-a-number")
            _write_reference(rows, path)
            with self.assertRaises(ValueError):
                d11.load_reference(path)

    def test_load_reference_missing_column(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reference.csv"
            rows = _reference_rows()
            del rows[0]["y_pt"]
            _write_reference(rows, path)
            with self.assertRaises(ValueError):
                d11.load_reference(path)


class ComparePointTests(unittest.TestCase):
    def test_offset_sign_and_magnitude(self):
        # Local rate higher than paper -> positive offset (worse).
        got = d11.compare_point(0.2, 0.1, 28.2487)
        self.assertAlmostEqual(got["offset_pt"], 28.2487 * math.log10(2))
        self.assertFalse(got["local_zero"])
        self.assertFalse(got["within_half_width"])
        got = d11.compare_point(0.1, 0.1, 28.2487)
        self.assertEqual(got["offset_pt"], 0.0)
        self.assertTrue(got["within_half_width"])

    def test_half_width_boundary(self):
        # |offset| <= 0.19925 pt counts as within the half line width.
        inside = d11.compare_point(0.1, 0.1, 28.2487)
        self.assertTrue(inside["within_half_width"])
        ratio_edge = 10.0 ** (0.19925 / 28.2487)
        self.assertTrue(d11.compare_point(0.1 * ratio_edge, 0.1, 28.2487)
                        ["within_half_width"])
        outside = d11.compare_point(0.1 * 10.0, 0.1, 28.2487)
        self.assertFalse(outside["within_half_width"])
        self.assertEqual(outside["offset_pt"], 28.2487)

    def test_zero_local_rate_is_not_faked(self):
        got = d11.compare_point(0.0, 1e-4, 28.2487)
        self.assertIsNone(got["offset_pt"])
        self.assertFalse(got["within_half_width"])
        self.assertTrue(got["local_zero"])

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            d11.compare_point(-1.0, 0.1, 28.2487)
        with self.assertRaises(ValueError):
            d11.compare_point(0.1, 0.0, 28.2487)
        with self.assertRaises(ValueError):
            d11.compare_point(0.1, 0.1, 0.0)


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
        detection_algos = {r["algorithm"] for r in self.detection_records}
        self.assertEqual(detection_algos,
                         {"gn_paper", "gn_camera", "roi", "rl2", "rl3",
                          "rl4", "sr_npr", "wiener10"})
        phase_algos = {r["algorithm"] for r in self.phase_records}
        self.assertEqual(phase_algos, {"sr_phase", "sr_npr"})
        exposures = {r["exposure_ms"] for r in self.detection_records}
        self.assertEqual(exposures, {5, 10, 15, 20, 25, 30, 35, 40,
                                     50, 60, 70, 80})
        for exposure in exposures:
            totals = {r["empty_sites"] + r["occupied_sites"]
                      for r in self.detection_records
                      if r["exposure_ms"] == exposure}
            self.assertEqual(totals, {d11.EXPECTED_SITES_PER_EXPOSURE},
                             f"exposure {exposure} ms site total")
        variants = d11.build_variants(self.detection_records,
                                      self.phase_records)
        self.assertEqual(sorted(variants),
                         ["gn_camera", "gn_paper", "rl2", "rl3", "rl4", "roi",
                          "sr_npr", "sr_npr_2nd", "sr_phase", "wiener10"])
        for variant, info in variants.items():
            self.assertEqual(len(info["records"]), 12, variant)
            self.assertEqual(info["group"], d11.VARIANT_GROUP[variant])

    def test_archived_rates_and_sites_verify(self):
        for records in (self.detection_records, self.phase_records):
            report = d11.verify_records(records)
            self.assertTrue(report["rate_consistent"], report["rate_mismatches"])
            self.assertTrue(report["sites_consistent"], report["site_mismatches"])
            self.assertLess(report["max_abs_fp_rate_delta"], 1e-9)
            self.assertLess(report["max_abs_fn_rate_delta"], 1e-9)

    def test_sr_npr_review_identical(self):
        review = d11.sr_npr_review(self.detection_records,
                                   self.phase_records)
        self.assertTrue(review["identical"])
        self.assertEqual(len(review["compared_exposures"]), 12)
        self.assertEqual(review["missing_in_first"], [])
        self.assertEqual(review["missing_in_second"], [])
        self.assertEqual(review["max_abs_diff"]["fp"], 0)
        self.assertEqual(review["max_abs_diff"]["fn"], 0)


def _small_inputs():
    detection = []
    phase = []
    for exposure in (5, 10, 20):
        detection.append(_record("gn_paper", exposure, 10, 5, 80000, 80000))
        detection.append(_record("gn_camera", exposure, 12, 8, 80000, 80000))
        detection.append(_record("roi", exposure, 20, 30, 80000, 80000))
        detection.append(_record("rl2", exposure, 15, 9, 80000, 80000))
        detection.append(_record("rl3", exposure, 14, 11, 80000, 80000))
        detection.append(_record("rl4", exposure, 13, 10, 80000, 80000))
        detection.append(_record("sr_npr", exposure, 25, 12, 80000, 80000))
        detection.append(_record("wiener10", exposure, 8, 6, 80000, 80000))
        phase.append(_record("sr_phase", exposure, 30, 40, 80000, 80000))
        phase.append(_record("sr_npr", exposure, 25, 12, 80000, 80000))
    return detection, phase


class BuildTests(unittest.TestCase):
    def test_build_comparison_rows_and_hits(self):
        detection, phase = _small_inputs()
        with tempfile.TemporaryDirectory() as directory:
            reference = d11.load_reference(
                _write_reference(_reference_rows(), Path(directory)
                                 / "reference.csv"))
            rows, summary = d11.build(detection, phase, reference)
        # 10 variants x 3 in-figure exposures x 2 kinds = 60 rows; every row
        # has a paper marker in this synthetic set.
        self.assertEqual(len(rows), 60)
        self.assertTrue(all(row["in_paper"] for row in rows))
        self.assertFalse(any(row["local_zero"] for row in rows))
        # GNS has two variants -> 2 x 3 exposures = 6 comparisons per kind.
        self.assertEqual(summary["hits"]["GNS"]["FP"]["compared"], 6)
        self.assertEqual(summary["hits"]["ROI"]["FP"]["compared"], 3)
        # SR primary variants are sr_npr + sr_phase (review duplicate excluded).
        self.assertEqual(summary["hits"]["SR"]["FN"]["compared"], 6)
        # Every variant appears in by_variant; sr_npr_2nd is the review copy.
        self.assertIn("sr_npr_2nd", summary["by_variant"])
        self.assertEqual(summary["by_variant"]["sr_npr_2nd"]["FP"]["compared"], 3)
        self.assertEqual(summary["zero_observations"], [])
        self.assertEqual(summary["local_only_count"], 0)

    def test_unmatched_exposures_are_local_only(self):
        detection, phase = _small_inputs()
        detection.append(_record("roi", 50, 0, 0, 80000, 80000))
        with tempfile.TemporaryDirectory() as directory:
            reference = d11.load_reference(
                _write_reference(_reference_rows(), Path(directory)
                                 / "reference.csv"))
            rows, summary = d11.build(detection, phase, reference)
        all_exposures = {r["exposure_ms"] for r in rows}
        self.assertEqual(all_exposures, {5, 10, 20, 50})
        local = [r for r in rows if not r["in_paper"]]
        self.assertTrue(local)
        self.assertEqual({r["exposure_ms"] for r in local}, {50})
        self.assertTrue(all(r["kind"] in ("FP", "FN") for r in local))
        # Zero local rate on a local-only row is reported, not invented.
        roi_50_fp = [r for r in local if r["method"] == "ROI"
                     and r["kind"] == "FP" and r["exposure_ms"] == 50]
        self.assertTrue(roi_50_fp[0]["local_zero"])
        self.assertIsNone(roi_50_fp[0]["offset_pt"])
        self.assertEqual(summary["local_only_count"], 20)

    def test_zero_local_not_within(self):
        detection, phase = _small_inputs()
        detection.append(_record("roi", 10, 0, 5, 80000, 80000))
        with tempfile.TemporaryDirectory() as directory:
            reference = d11.load_reference(
                _write_reference(_reference_rows(), Path(directory)
                                 / "reference.csv"))
            rows, summary = d11.build(detection, phase, reference)
        target = [r for r in rows if r["variant"] == "roi"
                  and r["exposure_ms"] == 10 and r["kind"] == "FP"][0]
        self.assertTrue(target["in_paper"])
        self.assertTrue(target["local_zero"])
        self.assertIsNone(target["offset_pt"])
        self.assertFalse(target["within_half_width"])
        self.assertIsNotNone(target["paper_error"])
        # The zero row is excluded from the 'within' count for ROI FP but
        # counted as a zero observation.
        self.assertIn({"method": "ROI", "variant": "roi", "kind": "FP",
                       "exposure_ms": 10}, summary["zero_observations"])
        self.assertEqual(summary["hits"]["ROI"]["FP"]["zero_local"], 1)

    def test_review_duplicate_not_double_counted_in_hits(self):
        detection, phase = _small_inputs()
        with tempfile.TemporaryDirectory() as directory:
            reference = d11.load_reference(
                _write_reference(_reference_rows(), Path(directory)
                                 / "reference.csv"))
            rows, summary = d11.build(detection, phase, reference)
        all_sr = [r for r in rows if r["method"] == "SR"]
        variants_in_sr = {r["variant"] for r in all_sr}
        self.assertEqual(variants_in_sr, {"sr_npr", "sr_phase", "sr_npr_2nd"})
        # hits (primary only) counts sr_npr + sr_phase; the duplicate appears
        # only in by_variant.
        self.assertEqual(summary["hits"]["SR"]["FP"]["compared"], 6)
        self.assertEqual(summary["by_variant"]["sr_npr_2nd"]["FP"]["compared"], 3)


class MainTests(unittest.TestCase):
    def test_main_writes_metrics_and_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_path = _write_reference(_reference_rows(),
                                              root / "reference.csv")
            out = root / "fig11-20261215" / "metrics.json"
            with contextlib.redirect_stdout(io.StringIO()):
                d11.main(["--output", str(out),
                          "--reference", str(reference_path)])
            self.assertTrue(out.exists())
            csv_path = out.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            payload = json.loads(out.read_text(encoding="utf8"))
            self.assertIs(payload["paper_reproduced"], False)
            self.assertEqual(payload["figure11"]["reference_marker_count"], 30)
            self.assertEqual(payload["record_count"], 10 * 12 * 2)
            self.assertTrue(payload["verification"]["detection"]["rate_consistent"])
            self.assertTrue(payload["verification"]["detection"]["sites_consistent"])
            self.assertTrue(payload["sr_npr_review"]["identical"])
            with csv_path.open(encoding="utf8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 10 * 12 * 2)
            for row in rows:
                for key in ("offset_pt", "rate_delta", "paper_error",
                            "local_rate", "reference_x_pt",
                            "reference_y_pt"):
                    self.assertNotIn(row[key].lower(),
                                     ("nan", "inf", "-inf"),
                                     f"{key} of row {row}")

    def test_reference_required(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "metrics.json"
            with self.assertRaises(SystemExit):
                d11.main(["--output", str(out)])

    def test_comparison_csv_is_utf8_lf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_path = _write_reference(_reference_rows(),
                                              root / "reference.csv")
            out = root / "fig11" / "metrics.json"
            with contextlib.redirect_stdout(io.StringIO()):
                d11.main(["--output", str(out),
                          "--reference", str(reference_path)])
            content = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", content)
            self.assertTrue(content.endswith(b"\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
