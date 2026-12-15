"""Checks continuous first-hit switches, window coverage, archives and convergence."""

import csv, json, tempfile, unittest, sys
from decimal import Decimal as D, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dejmps_tolerance as dt


class ToleranceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.segments = dt.solve()
        cls.by = {t["target"]: t for t in cls.metrics["targets"]}

    def test_point_055_and_archives(self):
        check = self.metrics["cross_check"]
        self.assertLess(check["stopping_max_abs_diff"], D("1e-12"))
        self.assertLess(check["sensitivity_0.90_ratio_rel_diff"], D("1e-12"))
        self.assertEqual(
            dt.fmt(check["point_0.55"]["0.90"]["ratio"]), "1.0492414575314507952e+3"
        )
        self.assertEqual(
            dt.fmt(check["point_0.55"]["0.94"]["ratio"]), "1.0263265815041608680e+3"
        )
        for t, rnd in (("0.90", (7, 14)), ("0.94", (8, 15))):
            ep = self.by[t]["endpoints"]["right"]
            self.assertEqual((ep["deutsch_rounds"], ep["bennett_rounds"]), rnd)
            self.assertGreater(self.by[t]["endpoints"]["left"]["ratio"], D(1100))

    def test_switches_and_jumps(self):
        with localcontext() as ctx:
            ctx.prec = 50
            eps = D("1e-10")
            for t in ("0.90", "0.94"):
                item = self.by[t]
                sw = item["switches"]
                self.assertEqual(item["switch_count"], {"expected": 32, "found": 32})
                self.assertEqual(item["cells"], 33)
                self.assertEqual(sum(s["protocol"] == "deutsch" for s in sw), 11)
                self.assertEqual(sum(s["protocol"] == "bennett" for s in sw), 21)
                self.assertEqual(
                    [s["initial"] for s in sw], sorted(s["initial"] for s in sw)
                )
                for s in sw:
                    target = D(t)
                    dt_ = s["protocol"] == "deutsch"
                    self.assertEqual(s["from"] - s["to"], 1)
                    self.assertNotEqual(s["ratio_left"], s["ratio_right"])
                    fl = dt.first(s["initial"] - eps, dt_, target)[0]
                    fr = dt.first(s["initial"] + eps, dt_, target)[0]
                    self.assertEqual((fl, fr), (s["from"], s["to"]))

    def test_window_intervals_and_coverage(self):
        with localcontext() as ctx:
            ctx.prec = 90
            self._check_windows()

    def _check_windows(self):
        t90, t94 = self.by["0.90"], self.by["0.94"]
        w90 = t90["window_intervals"][0]
        w94 = t94["window_intervals"][0]
        self.assertEqual(len(t90["window_intervals"]), 1)
        self.assertEqual(len(t94["window_intervals"]), 1)
        self.assertEqual((w90["deutsch_rounds"], w90["bennett_rounds"]), (7, 14))
        self.assertEqual((w94["deutsch_rounds"], w94["bennett_rounds"]), (8, 15))
        self.assertAlmostEqual(float(w90["lo"]), 0.5478857172561299, places=15)
        self.assertAlmostEqual(float(w94["lo"]), 0.5471948084957822, places=15)
        self.assertEqual(w90["hi"], D("0.55"))
        self.assertEqual(w94["hi"], D("0.55"))
        self.assertAlmostEqual(
            float(t90["coverage_fraction"]), 0.0431486274259201, places=14
        )
        self.assertAlmostEqual(
            float(t94["coverage_fraction"]), 0.0572488062085273, places=14
        )
        for item in (t90, t94):
            self.assertEqual(item["partition_gap"], D(0))
            length = sum(
                (
                    s["hi"] - s["lo"]
                    for s in self.segments
                    if s["target"] == item["target"]
                ),
                D(0),
            )
            self.assertLess(abs(length - D("0.049")), D("1e-40"))
            for w in item["window_intervals"]:
                for a in (w["lo"], (w["lo"] + w["hi"]) / 2, w["hi"]):
                    val = dt.rf(a, w["deutsch_rounds"], w["bennett_rounds"])
                    self.assertTrue(D(900) - D("1e-20") <= val <= D(1100) + D("1e-20"))
        self.assertGreaterEqual(w94["lo"], D(0.501))
        self.assertLessEqual(w94["lo"], w90["lo"])

    def test_precision_and_deterministic_output(self):
        low, high = dt.analyze(50), dt.analyze(90)
        self.assertLess(dt.max_diff(low, high), D("1e-25"))
        self.assertLess(self.metrics["convergence"]["max_abs_diff"], D("1e-25"))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            dt.write_outputs(self.metrics, self.segments, out)
            raw = out.read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertNotIn(str(Path.home()).encode(), raw)
            loaded = json.loads(raw.decode("utf-8"))
            self.assertEqual(len(loaded["targets"]), 2)
            with out.with_name("comparison.csv").open(
                encoding="utf-8", newline=""
            ) as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), len(self.segments))
            self.assertEqual(rows[0]["target"], "0.90")


if __name__ == "__main__":
    unittest.main()
