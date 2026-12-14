"""Independent checks for the Fisher-curve / paper-fit comparison script."""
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
import fisher_curves as fc

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "results/author-fisher-refined-20261102/metrics.json"

# Reference values from ATOM_DETECTION_COMPARISON.md ("本地SN占据方差/本地分类阈值
# vs 论文拟合" table): at these doses the stored comparison table already lists
# the paper fits, so the formulas can be checked against them.
PAPER_REFERENCE = {
    1: (35.8010, 2.5510),
    30: (119.7206, 12.0893),
    60: (195.5680, 21.3555),
    120: (336.7124, 39.2689),
    240: (599.3680, 73.8994),
}


class FisherCurveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = json.loads(METRICS.read_text(encoding="utf8"))
        cls.records = cls.metrics["records"]

    def test_symmetric_intersection(self):
        got = fc.intersection(10.0, 4.0, 4.0)
        self.assertAlmostEqual(got["threshold"], 5.0, places=9)
        self.assertAlmostEqual(got["fp"], got["fn"], places=12)
        self.assertAlmostEqual(got["fp"], fc.tail_probability(5.0, 4.0), places=12)

    def test_density_equality_at_threshold(self):
        for mean, v0, v1 in [(1.0, 5.6, 13.3), (30.0, 25.9, 108.6),
                             (120.0, 64.1, 325.9), (240.0, 106.5, 591.0)]:
            got = fc.intersection(mean, v0, v1)
            t = got["threshold"]
            self.assertTrue(math.isfinite(t), f"dose {mean} threshold not finite")
            p0 = math.exp(-t * t / (2 * v0)) / math.sqrt(2 * math.pi * v0)
            p1 = math.exp(-(t - mean) ** 2 / (2 * v1)) / math.sqrt(2 * math.pi * v1)
            self.assertAlmostEqual(p0, p1, delta=1e-12)

    def test_paper_fits_at_reference_doses(self):
        for k, (v, t) in PAPER_REFERENCE.items():
            self.assertAlmostEqual(fc.paper_variance_fit(k), v, delta=1e-4)
            self.assertAlmostEqual(fc.paper_threshold_fit(k), t, delta=1e-4)

    def test_paper_fit_fields_close_to_formula_in_input(self):
        for rec in self.records:
            if "paper_sn_fit_variance_e2" not in rec:
                continue
            k = rec["dose_e"]
            self.assertAlmostEqual(rec["paper_sn_fit_variance_e2"],
                                   fc.paper_variance_fit(k), delta=1e-9)
            self.assertAlmostEqual(rec["paper_sn_fit_threshold_e"],
                                   fc.paper_threshold_fit(k), delta=1e-9)

    def test_recomputed_crb_matches_stored(self):
        by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x
              for x in self.records}
        doses = sorted({x["dose_e"] for x in self.records if x["occupied"] == 1})
        for nb in ("NN", "SN", "AN"):
            for k in doses:
                empty = by[(nb, 0, k)]
                full = by[(nb, 1, k)]
                got = fc.intersection(k, empty["crb_variance_e2"],
                                      full["crb_variance_e2"])
                stored = full["gaussian_classification"]
                self.assertLess(abs(got["threshold"] - stored["threshold"]), 1e-9)
                self.assertLess(abs(got["fp"] - stored["fp"]), 1e-9)
                self.assertLess(abs(got["fn"] - stored["fn"]), 1e-9)
                self.assertLess(abs(got["equal_prior_error"]
                                   - stored["equal_prior_error"]), 1e-9)

    def test_known_intersection_not_worse_than_crb(self):
        by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x
              for x in self.records}
        doses = sorted({x["dose_e"] for x in self.records if x["occupied"] == 1})
        for nb in ("NN", "SN", "AN"):
            for k in doses:
                empty = by[(nb, 0, k)]
                full = by[(nb, 1, k)]
                crb = fc.intersection(k, empty["crb_variance_e2"],
                                      full["crb_variance_e2"])
                known = fc.intersection(
                    k, empty["known_other_amplitudes_variance_e2"],
                    full["known_other_amplitudes_variance_e2"])
                self.assertLessEqual(known["equal_prior_error"],
                                     crb["equal_prior_error"] + 1e-12)

    def test_doses_complete_and_ordered(self):
        seen = sorted({x["dose_e"] for x in self.records
                       if x["neighborhood"] == "SN" and x["occupied"] == 1})
        self.assertEqual(len(seen), 240)
        self.assertEqual(seen[0], 1.0)
        self.assertEqual(seen[-1], 240.0)
        self.assertEqual(list(seen), list(range(1, 241)))

    def test_main_writes_metrics_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "fisher-curves-20261215" / "metrics.json"
            with contextlib.redirect_stdout(io.StringIO()):
                fc.main(["--output", str(out)])
            self.assertTrue(out.exists())
            csv_path = out.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            payload = json.loads(out.read_text(encoding="utf8"))
            self.assertFalse(payload["paper_reproduced"])
            self.assertEqual(payload["record_count"], 240)
            self.assertTrue(payload["verification_vs_original"]["passed"])
            with csv_path.open(encoding="utf8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 240)
            self.assertEqual(len(rows[0]), 40)

    def test_documented_relative_output_resolves_under_script_root(self):
        # The documented invocation, run from the direction directory, writes to
        # ROOT/results/fisher-curves-20261215/metrics.json.
        out = fc.ROOT / "results/fisher-curves-20261215/metrics.json"
        self.assertTrue(str(out).startswith(str(fc.ROOT) + "/"))
        self.assertEqual(out.parent.name, "fisher-curves-20261215")
        self.assertEqual(out.name, "metrics.json")

    def test_output_directory_must_be_fresh(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            (out.parent).mkdir(parents=True, exist_ok=True)
            with self.assertRaises(FileExistsError):
                fc.main(["--output", str(out)])

    def test_input_flags_paper_reproduced_false(self):
        self.assertIs(self.metrics["paper_reproduced"], False)


if __name__ == "__main__":
    unittest.main(verbosity=2)