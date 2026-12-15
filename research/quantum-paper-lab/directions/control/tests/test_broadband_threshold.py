"""Regression and independent numerical checks of threshold diagnostics."""
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/"scripts/broadband_threshold.py"
spec = importlib.util.spec_from_file_location("threshold", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ThresholdTests(unittest.TestCase):
    def test_old_formula_and_grid(self):
        d = m.evaluate()
        self.assertEqual(d["original_continuous_passes"], 1)
        self.assertEqual(d["discrete_passes"], 10)
        self.assertLess(d["max_root_check_error"], 2e-12)
        for f, e, p in m.CASES:
            self.assertAlmostEqual(m.grid_width(f, e, .51), p, places=12)
            for t in (.505, .51, .5102818767333256, .515):
                self.assertAlmostEqual(m.width(f, e, t), m.numerical_width(f, e, t), places=10)

    def test_continuous_conflicts(self):
        groups = m.evaluate()["groups"]
        for key in ("fig5", "all"):
            self.assertFalse(groups[key]["continuous"]["nonempty"])
            self.assertFalse(groups[key]["rounded_051"]["nonempty"])
        self.assertTrue(groups["fig6"]["continuous"]["nonempty"])
        a = groups["all"]["continuous"]
        self.assertEqual((a["lower_case"], a["upper_case"]), ("6/1", "5/0.4"))
        # Every width at the midpoint of the fig6 interval meets the original tolerance.
        b = groups["fig6"]["continuous"]
        t = (b["lower"]+b["upper"])/2
        self.assertTrue(all(abs(m.numerical_width(f, e, t)-p) <= .05 for f, e, p in m.CASES[5:]))

    def test_minimax(self):
        for cases in (m.CASES, m.CASES[:5], m.CASES[5:]):
            result = m.minimax(cases)
            d, t = result["max_abs_error"], result["threshold"]
            self.assertFalse(m.bounds(cases, d-1e-8)["nonempty"])
            self.assertTrue(m.bounds(cases, d+1e-8)["nonempty"])
            errors = [m.numerical_width(f, e, t)-p for f, e, p in cases]
            self.assertAlmostEqual(max(errors), -min(errors), places=10)
            self.assertAlmostEqual(max(map(abs, errors)), d, places=10)
        self.assertAlmostEqual(m.minimax(m.CASES)["max_abs_error"], .1128679393959, places=10)

    def test_discrete_endpoints(self):
        for c in m.CASES:
            f, e, p = c
            i = m.interval(c, discrete=True)
            n = round(p/.2)
            self.assertFalse(i["lower_closed"])
            self.assertTrue(i["upper_closed"])
            # Exact F at the next sample accepts that sample, hence open lower end.
            self.assertGreaterEqual(m.fidelity(f, e, (n+1)*.1), i["lower"])
            self.assertEqual(m.fidelity(f, e, n*.1), i["upper"])
            mid = (i["lower"]+i["upper"])/2
            self.assertAlmostEqual(m.grid_width(f, e, mid), p, places=12)
        b = m.bounds(m.CASES, discrete=True)
        self.assertLess(b["lower"], .51)
        self.assertGreater(b["upper"], .51)
        self.assertFalse(b["lower_closed"])
        self.assertTrue(b["upper_closed"])
        point = dict(lower=1., upper=1., lower_closed=False, upper_closed=True)
        self.assertFalse(m.intersection([point])["nonempty"])

    def test_output_contract(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)/"metrics.json"
            command = [sys.executable, "-B", str(SCRIPT), "--output", str(out)]
            subprocess.run(command, check=True)
            before = {p.name: p.read_bytes() for p in Path(root).iterdir()}
            subprocess.run(command, check=True)
            self.assertEqual(before, {p.name: p.read_bytes() for p in Path(root).iterdir()})
            self.assertEqual(set(before), {"metrics.json", "comparison.csv"})
            for raw in before.values():
                self.assertNotIn(b"\r", raw)
                self.assertNotIn(root.encode(), raw)
                self.assertNotIn(os.fsencode(Path.home()), raw)
                raw.decode("utf-8")
            with (Path(root)/"comparison.csv").open(encoding="utf-8") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 10)
            self.assertFalse(json.loads(out.read_text())["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
