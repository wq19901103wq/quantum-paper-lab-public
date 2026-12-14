"""Independent checks for the joint-diagnostic script (fisher_joint.py)."""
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
import fisher_joint as fj

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "results/author-fisher-refined-20261102/metrics.json"

# Reference values produced by a deterministic run of fisher_joint.py with the
# archived inputs; used to catch accidental regressions in the math.
REFERENCE = {
    1: {"v0_low": 2.321798794550461, "v0_high": 31.04945499196838,
        "t_pred_crb": 3.361162714341117, "t_pred_known": 3.3369100027233256,
        "t_local_crb": 2.3771189404214947,
        "second_root_low": -2.689700967224543},
    120: {"v0_low": 73.87710031979124, "v0_high": 8.582182637444406e10,
          "t_pred_crb": 37.45681458923922, "t_pred_known": 37.023776513503414,
          "t_local_crb": 37.836218291989454,
          "second_root_low": -106.72750945517205},
    240: {"v0_low": 114.52260895107743, "v0_high": 5.86995736801392e22,
          "t_pred_crb": 72.07752748386818, "t_pred_known": 71.18438899419012,
          "t_local_crb": 72.41545921448042},
}

PAPER_REFERENCE = {
    1: (35.8010, 2.5510),
    30: (119.7206, 12.0893),
    60: (195.5680, 21.3555),
    120: (336.7124, 39.2689),
    240: (599.3680, 73.8994),
}


def _density(mean, t, v0, v1):
    """Independent N(0,v0) / N(mean,v1) density at t."""
    return (math.exp(-t * t / (2 * v0)) / math.sqrt(2 * math.pi * v0),
            math.exp(-(t - mean) ** 2 / (2 * v1)) / math.sqrt(2 * math.pi * v1))


def _Q(x):
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def _ep(mean, t, v0, v1):
    return 0.5 * (_Q(t / math.sqrt(v0)) + _Q((mean - t) / math.sqrt(v1)))


class BackCalculationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = json.loads(METRICS.read_text(encoding="utf8"))
        cls.by = {(r["neighborhood"], r["occupied"], r["dose_e"]): r
                  for r in cls.metrics["records"]}
        cls.doses = sorted({x["dose_e"] for x in cls.metrics["records"]
                            if x["neighborhood"] == "SN" and x["occupied"] == 1})
        cls.rows = fj.build(cls.metrics["records"])[0]
        cls.row = {float(r["dose"]): r for r in cls.rows}

    def test_paper_fits_at_reference_doses(self):
        for k, (v, t) in PAPER_REFERENCE.items():
            self.assertAlmostEqual(fj.paper_variance_fit(k), v, delta=1e-4)
            self.assertAlmostEqual(fj.paper_threshold_fit(k), t, delta=1e-4)

    def test_no_solution_only_doses_9_and_10(self):
        cases = {float(r["dose"]): r["case"] for r in self.rows}
        self.assertEqual(cases[9.0], "no_solution")
        self.assertEqual(cases[10.0], "no_solution")
        no_sol = [k for k in self.doses if cases[k] == "no_solution"]
        self.assertEqual(no_sol, [9.0, 10.0])
        self.assertEqual(cases[8.0], "two_roots")
        self.assertEqual(cases[11.0], "two_roots")

    def test_both_branches_satisfy_density_equality(self):
        for r in self.rows:
            if r["case"] != "two_roots":
                continue
            k = float(r["dose"])
            vp = float(r["paper_variance_fit"])
            tp = float(r["paper_threshold_fit"])
            for side in ("low", "high"):
                v0 = float(r["v0_" + side])
                pa, pb = _density(k, tp, v0, vp)
                self.assertAlmostEqual(pa / pb, 1.0, delta=1e-7,
                                       msg=f"dose {k} branch {side}")

    def test_back_calculated_reference_branches(self):
        for k, ref in REFERENCE.items():
            for key in ("v0_low", "v0_high"):
                got = self.row[k][key]
                self.assertAlmostEqual(1.0, got / ref[key], delta=1e-9,
                                       msg=f"dose {k} {key}")

    def test_double_root_when_C_equals_one(self):
        # mean=10, t=10, v1 = e*t^2 -> alpha=0, C=log(v1/t^2)=1.
        v1 = math.e * 100.0
        got = fj.back_calculate_empty_variance(10.0, v1, 10.0)
        self.assertEqual(got["status"], "double_root")
        self.assertAlmostEqual(got["branches"][0], 100.0, places=9)
        self.assertAlmostEqual(got["c"], 1.0, places=12)

    def test_no_solution_when_C_below_one(self):
        # mean=10, t=10, v1=t^2 -> alpha=0, C=log(1)=0 < 1.
        got = fj.back_calculate_empty_variance(10.0, 100.0, 10.0)
        self.assertEqual(got["status"], "no_solution")
        self.assertEqual(got["branches"], [])

    def test_row_structure_fills_branches_increasing(self):
        for r in self.rows:
            if r["case"] == "two_roots":
                self.assertLess(float(r["v0_low"]), float(r["v0_high"]))
                t2 = float(r["paper_threshold_fit"]) ** 2
                self.assertLess(float(r["v0_low"]), t2)
                self.assertGreater(float(r["v0_high"]), t2)


class OptimalityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        metrics = json.loads(METRICS.read_text(encoding="utf8"))
        cls.rows = fj.build(metrics["records"])[0]

    def test_threshold_is_optimal_single_threshold_for_every_solvable_branch(self):
        for r in self.rows:
            if r["case"] != "two_roots":
                continue
            k = float(r["dose"])
            vp = float(r["paper_variance_fit"])
            tp = float(r["paper_threshold_fit"])
            for side in ("low", "high"):
                v0 = float(r["v0_" + side])
                self.assertEqual(int(r["is_opt_" + side]), 1,
                                 msg=f"dose {k} branch {side}")
                # T_p is a density-equality root and the ep it gives is no worse
                # than the always-empty/always-occupied limits.
                self.assertLessEqual(_ep(k, tp, v0, vp), 0.5 + 1e-12)
                # T_p is a root of the quadratic.
                a, b, c = (1 / v0 - 1 / vp, 2 * k / vp,
                           -k * k / vp - math.log(vp / v0))
                self.assertLess(abs(a * tp * tp + b * tp + c),
                                1e-6 * max(1.0, abs(a) * tp * tp),
                                msg=f"dose {k} branch {side}")

    def test_ep_at_threshold_not_above_ep_at_other_root(self):
        for r in self.rows:
            if r["case"] != "two_roots":
                continue
            k = float(r["dose"])
            vp = float(r["paper_variance_fit"])
            tp = float(r["paper_threshold_fit"])
            for side in ("low", "high"):
                v0 = float(r["v0_" + side])
                other = r["second_root_" + side]
                self.assertTrue(other, msg=f"dose {k} branch {side}")
                self.assertLessEqual(_ep(k, tp, v0, vp),
                                     _ep(k, float(other), v0, vp) + 1e-12,
                                     msg=f"dose {k} branch {side}")

    def test_no_solution_rows_have_no_branches(self):
        for r in self.rows:
            if r["case"] != "no_solution":
                continue
            self.assertIsNone(r["v0_low"])
            self.assertIsNone(r["v0_high"])
            self.assertEqual(int(r["is_opt_low"]), 0)
            self.assertEqual(int(r["is_opt_high"]), 0)

    def test_known_optimal_single_threshold_matches_stored(self):
        metrics = json.loads(METRICS.read_text(encoding="utf8"))
        by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x
              for x in metrics["records"]}
        mx = 0.0
        for r in self.rows:
            k = float(r["dose"])
            stored = by[("SN", 1, k)]["gaussian_classification"]["threshold"]
            mx = max(mx, abs(float(r["t_local_crb"]) - stored))
        self.assertLess(mx, 1e-9)


class ReplaceOccupiedPredictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        metrics = json.loads(METRICS.read_text(encoding="utf8"))
        cls.rows = fj.build(metrics["records"])[0]
        cls.row = {float(r["dose"]): r for r in cls.rows}

    def test_reference_predictions(self):
        for k, ref in REFERENCE.items():
            for key in ("t_pred_crb", "t_pred_known", "t_local_crb"):
                got = self.row[k][key]
                self.assertAlmostEqual(1.0, got / ref[key], delta=1e-9,
                                       msg=f"dose {k} {key}")

    def test_prediction_is_optimal_threshold_of_replaced_model(self):
        metrics = json.loads(METRICS.read_text(encoding="utf8"))
        by = {(x["neighborhood"], x["occupied"], x["dose_e"]): x
              for x in metrics["records"]}
        for r in self.rows:
            k = float(r["dose"])
            vp = float(r["paper_variance_fit"])
            v0_crb = by[("SN", 0, k)]["crb_variance_e2"]
            t_pred = float(r["t_pred_crb"])
            # independent fine-grid scan confirms the predicted threshold is
            # numerically the minimiser of (FP+FN)/2 on the grid.
            best_t, best_ep = None, math.inf
            for i in range(1, 8000):
                tt = 0.01 * i
                e = _ep(k, tt, v0_crb, vp)
                if e < best_ep:
                    best_ep, best_t = e, tt
            self.assertLess(abs(best_t - t_pred), 0.02,
                            msg=f"dose {k}: grid {best_t} vs {t_pred}")
            self.assertLess(abs(best_ep - _ep(k, t_pred, v0_crb, vp)), 1e-4)


class SmallTailTests(unittest.TestCase):
    def test_log_tail_matches_erfc_for_moderate_x(self):
        for x in (0.5, 1.0, 2.0, 5.0, 10.0, 20.0):
            self.assertAlmostEqual(fj.log_tail(x),
                                   math.log(0.5 * math.erfc(x / math.sqrt(2.0))),
                                   places=12)

    def test_log_tail_underflow_safe(self):
        # erfc reaches exact 0.0 well before x = 50 in double precision.
        self.assertEqual(0.5 * math.erfc(50.0 / math.sqrt(2.0)), 0.0)
        lt = fj.log_tail(50.0)
        self.assertTrue(math.isfinite(lt))
        self.assertLess(lt, -100.0)
        self.assertLess(fj.log_tail(100.0), lt)  # monotone decreasing

    def test_log_tail_for_negative_x_is_bounded(self):
        # Q(x) >= 0.5 for x <= 0, so log Q(x) >= log(0.5).
        self.assertGreaterEqual(fj.log_tail(-1.0), math.log(0.5) - 1e-12)

    def test_optimal_single_threshold_tiny_roots(self):
        # A well-separated pair must return a finite best threshold even when
        # both FP and FN underflow to zero at the density-equality roots.
        got = fj.optimal_single_threshold(2000.0, 200.0, 1000.0)
        self.assertIsNotNone(got["threshold"])
        self.assertEqual(got["equal_prior_error"], 0.0)
        self.assertGreater(got["threshold"], 100.0)


class MainTests(unittest.TestCase):
    def _run(self, d):
        out = Path(d) / "run" / "metrics.json"
        with contextlib.redirect_stdout(io.StringIO()):
            fj.main(["--output", str(out)])
        return out

    def test_main_writes_metrics_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out = self._run(d)
            self.assertTrue(out.exists())
            csv_path = out.with_name("comparison.csv")
            self.assertTrue(csv_path.exists())
            payload = json.loads(out.read_text(encoding="utf8"))
            self.assertFalse(payload["paper_reproduced"])
            self.assertEqual(payload["record_count"], 240)
            self.assertEqual(payload["summary"]["case_counts"]["no_solution"], 2)
            self.assertEqual(payload["summary"]["case_counts"]["two_roots"], 238)
            self.assertEqual(payload["summary"]["no_solution_doses"], [9.0, 10.0])
            self.assertIn("v0_low_over_crb", payload["summary"]["back_calculated_v0_vs_archived_empty"])

    def test_csv_rectangular_lf(self):
        with tempfile.TemporaryDirectory() as d:
            out = self._run(d)
            csv_path = out.with_name("comparison.csv")
            with csv_path.open(newline="", encoding="utf8") as f:
                rows = list(csv.reader(f))
            self.assertEqual(len(rows), 241)
            widths = {len(r) for r in rows}
            self.assertEqual(len(widths), 1, msg="non-rectangular CSV")
            raw = csv_path.read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertTrue(raw.endswith(b"\n"))

    def test_deterministic_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            o1 = self._run(d + "/a")
            o2 = self._run(d + "/b")
            self.assertEqual(o1.read_bytes(), o2.read_bytes())
            self.assertEqual(o1.with_name("comparison.csv").read_bytes(),
                             o2.with_name("comparison.csv").read_bytes())

    def test_archive_is_protected(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "metrics.json"
            source.write_text("{}")
            with self.assertRaises(ValueError):
                fj.main(["--metrics", str(source), "--output", str(source)])
            self.assertEqual(source.read_text(), "{}")

    def test_visible_markers_and_inverse_gaussian_check(self):
        data = fj.figure5(json.loads(METRICS.read_text())["records"])
        points = data["points"]
        self.assertEqual(len(points), 47)
        self.assertEqual(len(data["inferred"]), 23)
        self.assertEqual(sum("fit" in r for r in points), 8)
        self.assertAlmostEqual(points[0]["dose"], 14.407, delta=.003)
        for r in data["inferred"]:
            k = r["dose"]
            q = [x for x in points if x["neighborhood"] == r["neighborhood"] and x["dose"] == k]
            self.assertEqual(len(q), 2)
            opt = fj.optimal_single_threshold(k, r["v0"], r["v1"])
            self.assertAlmostEqual(r["threshold"], opt["threshold"], places=10)
            for x in q:
                self.assertAlmostEqual(opt[x["rate"]] / x["paper"], 1., places=10)
                diff = math.log10(x["crb"]["rate"]) - math.log10(x["paper"])
                self.assertAlmostEqual(diff, x["crb"]["offset_pt"] / fj.DECADE_PT)

    def test_non_solvable_dose_rows_blank_branches(self):
        with tempfile.TemporaryDirectory() as d:
            out = self._run(d)
            with out.with_name("comparison.csv").open(newline="", encoding="utf8") as f:
                rows = list(csv.DictReader(f))
            ns = [r for r in rows if r["case"] == "no_solution"]
            self.assertEqual(len(ns), 2)
            for r in ns:
                self.assertEqual(r["v0_low"], "")
                self.assertEqual(r["v0_high"], "")
                self.assertEqual(r["is_opt_low"], "0")
                self.assertEqual(r["is_opt_high"], "0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
