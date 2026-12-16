"""Trend, state and CLI regression tests for sivak_distances."""

import csv, importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/sivak_distances.py"
spec = importlib.util.spec_from_file_location("distances", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = m.analyze()

    def test_helpers(self):
        self.assertEqual(m.ranks([2, 1, 1, 3]), [3.0, 1.5, 1.5, 4.0])
        lin, rho = m.trend([1, 2, 4, 8], ds=(1, 2, 3, 4))
        self.assertAlmostEqual(lin, 2.3)
        self.assertAlmostEqual(rho, 1.0)
        self.assertIsNone(m.corr([1, 1], [1, 2]))
        self.assertEqual((m.change(2, 3), m.pick([-2, -1], -1)), (0.5, -1))

    def test_full_and_states(self):
        r = self.r
        self.assertEqual(
            (
                r["status_scope"],
                r["paper_reproduced"],
                r["training_runs"],
                r["new_eval_shots"],
            ),
            ("execution", False, 0, 0),
        )
        self.assertAlmostEqual(r["full"]["1"]["overall"], 8.01988025, places=6)
        self.assertAlmostEqual(r["full"]["10"]["relative"], -0.1230656, places=6)
        self.assertAlmostEqual(r["full"]["30"]["overall"], 1.2667707, places=6)
        for tol, n in (("0.1", 76), ("0.01", 3)):
            b = r["threshold_states"][tol]
            self.assertEqual((b["valid_states"], b["excluded_states"]), (n, 0))
            for p in ("1", "10", "30"):
                s = b["P"][p]
                self.assertEqual(s["sign_counts"]["linear"], [0, n, 0, 0])
                self.assertEqual(s["sign_counts"]["rank"], [0, n, 0, 0])
                self.assertTrue(s["stable"]["linear"] and s["stable"]["rank"])
                self.assertFalse(s["worst"]["linear"]["reversed"])
                self.assertEqual(s["worst"]["linear"]["deleted_d"], 3)
        p10 = r["threshold_states"]["0.1"]["P"]["10"]
        self.assertTrue(p10["d15_d13_range"][0] < 0 < p10["d15_d13_range"][1])
        p1 = r["threshold_states"]["0.1"]["P"]["1"]
        self.assertTrue(p1["d15_d13_range"][0] > 0 > p1["d15_d3_range"][1])
        self.assertLess(r["threshold_states"]["0.01"]["P"]["30"]["d15_d3_range"][1], 0)

    def test_local_p30(self):
        loc = self.r["local_p30"]
        a, b = loc["main"]["0.1"], loc["main"]["0.01"]
        self.assertEqual(loc["trajectories"], ["r0", "r1", "r2"])
        self.assertEqual((a["candidate_states"], a["valid_states"]), (4, 2))
        self.assertEqual(
            [s["epochs"] for s in a["states"]],
            [[130, 140, 150, 160, 170, 180], [140, 150, 160, 170, 180]],
        )
        self.assertEqual(
            (b["valid_states"], b["states"][0]["epochs"]),
            (1, [130, 140, 150, 160, 170, 180]),
        )
        self.assertEqual(a["paper"]["sign_counts"]["linear"], [0, 2, 0, 0])
        self.assertEqual(a["local_mean"]["sign_counts"]["linear"], [0, 2, 0, 0])
        self.assertLess(a["local_mean"]["d15_d3_range"][1], 0)
        ext = loc["extended_fixed"]
        self.assertEqual((ext["n"], ext["epochs"]), (12, list(range(220, 331, 10))))
        self.assertTrue(ext["paper"]["linear"] > 0 < ext["local_mean"]["linear"])
        self.assertLess(ext["local_mean"]["d15_d13"], 0)

    def test_cli_lf_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new" / "metrics.json"
            cmd = [sys.executable, "-B", str(SCRIPT), "--output", str(out)]
            subprocess.run(cmd, check=True, cwd=tmp)
            self.assertEqual(json.loads(out.read_text()), self.r)
            p = out.with_name("comparison.csv")
            self.assertNotIn(b"\r\n", p.read_bytes())
            with p.open(newline="", encoding="utf-8") as f:
                self.assertEqual(
                    len(list(csv.DictReader(f))), len(m.comparison_rows(self.r))
                )
            first = (out.read_bytes(), p.read_bytes())
            subprocess.run(cmd, check=True, cwd=tmp)
            self.assertEqual(first, (out.read_bytes(), p.read_bytes()))


if __name__ == "__main__":
    unittest.main()
