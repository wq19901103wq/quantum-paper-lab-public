import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zhang_calibration.py"
sys.path.insert(0, str(SCRIPT.parent))
import zhang_calibration as z


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.rows = z.calculate()
        cls.ps = z.points()

    def test_baseline_standard_unchanged(self):
        self.assertEqual(len(self.rows), 62)
        self.assertEqual([b["passed"] for b in self.m["baseline"]],
                         [1, 7, 7, 2, 1, 1, 1, 7, 4])
        self.assertEqual(sum(b["passed"] for b in self.m["baseline"][:8]), 27)
        for r in self.rows:
            self.assertEqual(r["tolerance"], z.TOL)
            self.assertEqual(r["passed"], abs(r["delta"]) <= z.TOL)
            self.assertAlmostEqual(r["delta"], r["calculated"] - r["paper"],
                                   places=15)
        self.assertFalse(self.m["paper_reproduced"])
        self.assertEqual(self.m["fig10_error_db"], z.ERR)
        self.assertLessEqual(self.m["calibration_factor_interval"][0], 1.)
        self.assertGreaterEqual(self.m["calibration_factor_interval"][1], 1.)

    def test_affine_n_and_halfplanes(self):
        for p in self.ps[::3]:
            for bc, t in ((z.BOB_B, 1.), (z.BETA, .73)):
                co = z.ncoeff(p, bc)
                for c in (z.CLO, 1., z.CHI):
                    pr = (c * p["nominal"][0], c * p["nominal"][1])
                    direct = z.zi.ev(z.zi.coef(pr, bc), t)
                    self.assertAlmostEqual(z.eval_n(co, c, t), direct, places=13)
        # Synthetic feasibility: q >= 0.1 and q <= 0.2 is nonempty.
        ok = z.solve_halfplanes([(1., 0., -.1), (-1., 0., .2)])
        self.assertTrue(ok["feasible"])
        self.assertGreaterEqual(ok["q"], .1)
        self.assertLessEqual(ok["q"], .2)
        bad = z.solve_halfplanes([(1., 0., -.5), (-1., 0., .4)])
        self.assertFalse(bad["feasible"])

    def test_fixed_t1_exact_empty(self):
        for name, bob, bc in (("Bob", True, z.BOB_B),
                              ("Victor", False, z.BETA)):
            case = self.m["fixed_t1"][name]
            self.assertEqual(case["t"], 1.)
            self.assertEqual(case["bob"], bob)
            self.assertFalse(case["feasible"])
            self.assertIsNone(case["witness"])
            self.assertEqual(case["reason"], "c_interval_empty")
            self.assertLess(case["gap"], 0.)
            self.assertGreater(case["c_interval"][0], case["c_interval"][1])
            ineq = z.one_constraints(self.ps, bc)
            self.assertTrue(all(len(row) == 3 for row in ineq))
            # The fidelity half-plane system itself is already empty, so the
            # additional physical inequalities S,A>0,SA>=1 cannot restore it.
            self.assertFalse(z.solve_halfplanes(ineq)["feasible"])

    def test_victor_open_t_analytic_exclusion(self):
        case = self.m["victor_open_t"]
        self.assertEqual(case["status"], "excluded")
        self.assertFalse(case["feasible"])
        self.assertIsNone(case["witness"])
        self.assertLess(case["v_max"], 0.)
        self.assertLess(case["w_max"], 0.)
        self.assertGreater(case["violation_margin"], 0.)
        self.assertTrue(0. <= case["v_argmax"] <= 1.)
        self.assertTrue(0. <= case["w_argmax"] <= 1.)
        self.assertIn("no t/c grid", case["method"])
        by = {p["key"]: p for p in self.ps}
        pt, psq = by["triangle@60"], by["square@60"]
        at, bs = z.D0 - pt["L"], z.D0 - psq["U"]
        ct, cs = z.ncoeff(pt, z.BETA), z.ncoeff(psq, z.BETA)
        for t, c in ((0.05, z.CLO), (.7, 1.), (1., z.CHI)):
            direct = z.eval_n(ct, c, t) / at - z.eval_n(cs, c, t) / bs
            u, v = case["u_coeff"], case["v_coeff"]
            poly = u[0] + u[2] * t * t + c * (v[0] + v[1] * t + v[2] * t * t)
            self.assertAlmostEqual(direct, poly, places=12)
            self.assertLess(direct, 0.)

    def test_cli_files(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "zhang-calibration" / "metrics.json"
            for i in range(2):
                subprocess.run([sys.executable, "-B", str(SCRIPT), "--output",
                                str(out)], check=True, capture_output=True)
                blob = out.read_bytes()
                if i == 0:
                    first = blob
            self.assertEqual(first, blob)
            doc = json.loads(first)
            self.assertFalse(doc["paper_reproduced"])
            self.assertIsNone(doc["fixed_t1"]["Bob"]["witness"])
            self.assertIsNone(doc["victor_open_t"]["witness"])
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertTrue(raw.decode("utf-8").endswith("\n"))
            table = list(csv.DictReader(raw.decode("utf-8").splitlines()))
            self.assertEqual(len(table), 62)
            self.assertEqual(list(table[0]), z.CSVFIELDS)
            for r in table:
                self.assertEqual(float(r["tolerance"]), z.TOL)


if __name__ == "__main__":
    unittest.main()
