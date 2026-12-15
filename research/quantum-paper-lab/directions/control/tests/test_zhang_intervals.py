import csv, json, math, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zhang_intervals.py"
sys.path.insert(0, str(SCRIPT.parent))
import zhang_intervals as z


class IntervalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.rows = z.calculate()
        cls.data, cls.pairs = z.load_fig10()
        cls.pts = z.make_points(cls.data, cls.pairs)

    def test_baseline_and_intervals(self):
        self.assertEqual(len(self.rows), 62)
        simulated = [b for b in self.m["baseline"] if b["model"] != "offline"]
        self.assertEqual(sum(b["interval_total"] for b in simulated), 48)
        self.assertEqual(sum(b["interval_overlaps_paper"] for b in simulated), 25)
        self.assertEqual([s["passed"] for s in self.m["baseline"]],
                         [1, 7, 7, 2, 1, 1, 1, 7, 4])
        for r in self.rows:
            self.assertEqual(r["passed"], abs(r["delta"]) <= z.TOL)
            if r["model"] == "offline" or not round(r["power_mw"]):
                self.assertIsNone(r["interval_f_lo"])
            else:
                self.assertLessEqual(r["interval_f_lo"], r["interval_f_hi"])
                self.assertEqual(r["fig10_error_db"], z.ERR)
        self.assertTrue(any(r["interval_overlaps_paper"] and not r["passed"]
                            for r in self.rows))

    def test_translation(self):
        for bob, t, bc in ((True, 1., z.BOB_B), (False, .95, z.BETA)):
            for p in self.pts[::3]:
                for pr in (p["lo"], p["hi"]):
                    f = z.model_fidelity(pr, .93, bob, t)
                    self.assertAlmostEqual(
                        f, 2 / (z.D0 + z.ev(z.coef(pr, bc), t) / .93), places=13)
        p = self.pts[0]
        for bob, xi in ((True, .972), (False, .99)):
            t = 1. if bob else math.sqrt(.988)
            self.assertAlmostEqual(
                z.model_fidelity(p["nominal"], .988 * xi * xi, bob, t),
                z.base.propagate(p["nominal"], xi, bob), places=13)

    def test_witness_and_physics(self):
        u, qphys = self.m["unified"], self.m["parameters"]["q_physical_min"]
        for name, bob in (("Bob", True), ("Victor", False)):
            case = u[name]
            self.assertTrue(case["feasible"] and case["feasible_without_physical"])
            ws = [case["witness"]]
            if name == "Victor":
                self.assertTrue(0 < case["witness"]["t"] <= 1)
                self.assertEqual(case["interior_t095"]["t"], .95)
                ws.append(case["interior_t095"])
            for w in ws:
                self.assertTrue(w["all_verified"])
                self.assertTrue(0 < w["q"] <= z.QMAX and w["q"] >= qphys)
                if bob:
                    self.assertEqual(w["t"], 1.)
                for r in w["points"]:
                    self.assertLessEqual(abs(r["dev_s_db"]), z.ERR + 1e-14)
                    self.assertLessEqual(abs(r["dev_a_db"]), z.ERR + 1e-14)
                    self.assertTrue(r["physical"] and r["within_band"])
                    self.assertGreater(r["S"], 0)
                    self.assertGreater(r["A"], 0)
                    self.assertGreaterEqual(r["SA"], 1.)
                    f = z.model_fidelity((r["Vs"], r["Va"]), w["q"], bob, w["t"])
                    self.assertAlmostEqual(f, r["fidelity"], places=11)
                    self.assertLessEqual(abs(r["delta"]), z.TOL + 1e-12)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "metrics.json"
            for i in range(2):
                subprocess.run([sys.executable, "-B", str(SCRIPT), "--output",
                                str(out)], check=True, capture_output=True)
                blob = out.read_bytes()
                if i == 0:
                    first = blob
            self.assertEqual(first, blob)
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(len(list(csv.DictReader(raw.decode().splitlines()))), 62)
            doc = json.loads(first)
            self.assertEqual(doc["fig10_error_db"], z.ERR)
            self.assertFalse(doc["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
