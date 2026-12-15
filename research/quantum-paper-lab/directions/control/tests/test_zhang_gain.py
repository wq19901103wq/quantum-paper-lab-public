import csv, json, math, subprocess, sys, tempfile, unittest
from pathlib import Path

S = Path(__file__).resolve().parents[1] / "scripts/zhang_gain.py"
sys.path.insert(0, str(S.parent))
import zhang_gain as z
from zhang_teleport import fidelity, victor_variance


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.r = z.calculate()
        cls.n = [b[0] for b in z.B]

    def test_baseline(self):
        self.assertEqual(len(self.r), 62)
        self.assertEqual(
            [b["passed"] for b in self.m["baseline"]], [1, 7, 7, 2, 1, 1, 1, 7, 4]
        )
        self.assertEqual(
            sum(b.get("interval_overlaps_paper", 0) for b in self.m["baseline"]), 25
        )
        self.assertTrue(all(r["passed"] == (abs(r["delta"]) <= z.TOL) for r in self.r))

    def test_formula(self):
        self.assertEqual(z.q_intervals((1.0, 0.0, 0.0), 1.0, 4.0), [(1.0, 2.0)])
        o = z.opt(False)
        s, a = z.base.input_pair((2.3, 0.4), 0.972)
        c = z.qpoly(s, a, o)
        for g in (0.37, 1.0, 1.63):
            v = victor_variance(s, a, o, g, "x")
            self.assertAlmostEqual(z.qat(c, g), 1 + v, places=12)
            self.assertAlmostEqual(v, victor_variance(s, a, o, g, "p"), places=14)
        q = z.qat(c, 1.7)
        self.assertAlmostEqual(
            z.F(s, a, o, 1.7, 0.8), 2 / q * math.exp(-2 * 0.7**2 * 0.8 / q), places=14
        )
        self.assertAlmostEqual(
            z.F(s, a, o, 1.0), z.base.propagate((2.3, 0.4), 0.972), places=13
        )

    def test_vac(self):
        c = self.m["gain_vacuum_input"]["center"]
        e = self.m["gain_vacuum_input"]["fig10_error"]
        self.assertEqual([c[x]["min_incompatible"] for x in self.n], [6, 4, 4, 2])
        self.assertFalse(any(c[x]["feasible_all"] for x in self.n))
        self.assertEqual(
            [e[x]["feasible_all"] for x in self.n], [False, True, True, True]
        )
        self.assertEqual([e[x]["min_incompatible"] for x in self.n], [5, 0, 0, 0])
        for mode in (c, e):
            for x in self.n:
                v = mode[x]
                self.assertEqual(v["best_count"], v["verified_count"])
                self.assertEqual(v["min_incompatible"], 14 - v["best_count"])
                self.assertTrue(v["best_regions"] or v["g_common"])
                g = v["witness_g"]
                self.assertTrue(
                    any(l - 1e-9 <= g <= h + 1e-9 for l, h in v["best_regions"])
                )

    def test_joint(self):
        c = self.m["common_intensity"]["center"]
        e = self.m["common_intensity"]["fig10_error"]
        self.assertEqual([c[x]["best_count"] for x in self.n], [12, 13, 13, 13])
        self.assertFalse(any(c[x]["feasible_all"] for x in self.n))
        self.assertTrue(all(c[x]["max_full_gap"] < 0 for x in self.n))
        self.assertTrue(
            all(e[x]["feasible_all"] and e[x]["verified_count"] == 14 for x in self.n)
        )
        self.assertTrue(all(e[x]["max_full_gap"] > 0 for x in self.n))
        for mode in (c, e):
            for x in self.n:
                v = mode[x]
                self.assertEqual(v["verified_count"], v["best_count"])
                self.assertGreater(v["witness_I"], 0.0)
                self.assertTrue(
                    0 <= v["witness_I_interval"][0] <= v["witness_I_interval"][1]
                )

    def test_envelopes(self):
        for x in self.m["common_intensity"]["center"].values():
            self.assertTrue(x["gain_boxes"]["excluded"])
        self.assertAlmostEqual(z.k_bounds(1.0, 3.0, 0.5)[1], 2 / (0.5 - z.TOL) / math.e)
        self.assertIsNone(z.kiv((0, 0, 2.0), (0, 0, 2.0), 0.5, 1.0))
        self.assertEqual(z.kiv((0, 0, 4.0), (0, 0, 4.0), 0.5, 1.0), (0.0, 0.0))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            for i in range(2):
                subprocess.run(
                    [sys.executable, "-B", str(S), "--output", str(out)],
                    check=True,
                    capture_output=True,
                )
                b = out.read_bytes()
                if i == 0:
                    first = b
            self.assertEqual(first, b)
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            self.assertEqual(
                len(list(csv.DictReader(raw.decode("utf-8").splitlines()))), 62
            )
            doc = json.loads(first)
            self.assertNotIn(d, first.decode("utf-8"))
            self.assertFalse(doc["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
