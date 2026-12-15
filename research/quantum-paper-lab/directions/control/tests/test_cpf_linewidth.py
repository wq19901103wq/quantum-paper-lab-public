"""Independent checks for the cavity-linewidth joint diagnostic."""

import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cpf_joint
import cpf_linewidth as cpf


class LinewidthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.info = {k: cpf.loss_analysis(k) for k in cpf.KS}
        cls.bound = {k: cpf.fidelity_bounds(k, cls.info[k], cpf.COARSE) for k in cpf.KS}

    def test_energy_and_time_checks(self):
        for k in cpf.KS:
            row = cpf.fidelity_row(0.25, k, 100.0)
            self.assertLess(row["energy_residual"], 1e-9)
            td = cpf.time_domain(k, 0.25, 120.0, 3.0, h=cpf.H_COARSE)
            self.assertLess(td["energy_residual"], 1e-7)
            self.assertGreater(td["input_time"], 0)
        p1 = cpf.time_domain(1.0, 0.0, 240.0, 0.0)
        p2 = cpf.time_domain(2.0, 0.0, 120.0, 0.0)
        self.assertAlmostEqual(2 * p2["separation"], p1["separation"], delta=1e-6)
        pc = cpf.time_domain(0.5, 0.0, 240.0, 0.0, h=cpf.H_COARSE)
        pf = cpf.time_domain(0.5, 0.0, 240.0, 0.0, h=cpf.H_FINE)
        self.assertLess(abs(pc["separation"] - pf["separation"]), 1e-4)

    def test_k1_matches_previous_joint(self):
        old = cpf_joint.overlaps(0.25, 100, 3, 1.0)
        new = cpf.fidelity_row(0.25, 1.0, 100.0)
        self.assertAlmostEqual(old["F"], new["F_branch"], delta=1e-9)
        self.assertAlmostEqual(old["Ps"], new["Ps"], delta=1e-9)

    def test_loss_interval_and_positive_derivatives(self):
        refs = cpf_joint.reference_values()
        for k, info in self.info.items():
            self.assertLess(info["a_lo"], info["a_hi"])
            self.assertEqual(info["high_exclusion"]["unresolved"], 0)
            self.assertGreater(info["g2_low_monotone_margin"], 0)
            self.assertGreater(info["min_interval_monotone_margin"], 0)
            self.assertLess(info["tail_upper"], info["g2_lower"])
            lo, hi = info["a_lo"], info["a_hi"]
            self.assertAlmostEqual(
                cpf.loss_ps(lo, k, 2.0), refs["2c", "2"] - cpf.TOL["2c"], delta=1e-9
            )
            self.assertAlmostEqual(
                cpf.loss_ps(hi, k, 2.0), refs["2c", "2"] + cpf.TOL["2c"], delta=1e-9
            )
            for g in range(2, 7):
                center = refs["2c", str(g)]
                for a in (lo, (lo + hi) / 2, hi):
                    self.assertLessEqual(
                        abs(cpf.loss_ps(a, k, float(g)) - center), cpf.TOL["2c"] + 1e-10
                    )
            for a in (lo, (lo + hi) / 2, hi):
                pe = cpf.loss_ps(a, k, *cpf.LAB) / 4
                self.assertLessEqual(abs(pe - cpf.PAPER_PE), cpf.TOL["Pe"] + 1e-10)

    def test_fidelity_bounds_are_true_and_refute(self):
        refs = cpf_joint.reference_values()
        target = refs["2b", "100"]
        for k, info in self.info.items():
            b = self.bound[k]
            self.assertTrue(b["refuted"])
            for a in (info["a_lo"], info["display_a"], info["a_hi"]):
                f = cpf.fidelity_row(a, k, 100.0)["F_branch"]
                if b["side"] == "lower":
                    self.assertGreaterEqual(f, b["value"] - 1e-12)
                    self.assertGreater(b["value"], target + cpf.TOL["2b"])
                else:
                    self.assertLessEqual(f, b["value"] + 1e-12)
                    self.assertLess(b["value"], target - cpf.TOL["2b"])

    def test_global_units_are_invariant(self):
        inv = cpf.unit_invariance()
        self.assertLess(inv["max_frequency_diff"], 1e-6)
        self.assertLess(inv["time_lambda2_diff"], 1e-5)

    def test_outputs_and_repeatability(self):
        with tempfile.TemporaryDirectory() as td:
            d1, d2 = Path(td) / "a", Path(td) / "b"
            cpf.run(d1 / "metrics.json")
            cpf.run(d2 / "metrics.json")
            for name in ("metrics.json", "comparison.csv"):
                self.assertEqual((d1 / name).read_bytes(), (d2 / name).read_bytes())
            m = json.loads((d1 / "metrics.json").read_text(encoding="utf-8"))
            self.assertFalse(m["paper_reproduced"])
            self.assertEqual(m["unit_invariance"]["frequency"][0]["lam"], 2.0)
            for k in cpf.KS:
                row = m["by_k"][str(k)]
                self.assertFalse(row["satisfies_all_panels"])
                self.assertEqual(row["counts"]["Ps"], 5)
                self.assertEqual(row["counts"]["Pe"], 1)
                self.assertEqual(len(row["metrics2b"]), 5)
            with (d1 / "comparison.csv").open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 42)


if __name__ == "__main__":
    unittest.main()
