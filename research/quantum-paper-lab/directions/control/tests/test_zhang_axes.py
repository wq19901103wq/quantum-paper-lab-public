import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import zhang_axes as axes
import zhang_gain as gain
import zhang_joint as base
from zhang_teleport import IDEAL, victor_variance


class AxesTests(unittest.TestCase):
    def test_ideal_unequal(self):
        # Eq(4) independently expanded at ideal efficiency.
        s, a, gx, gp = 0.4, 3.0, 0.8, 1.15

        def q(g):
            return 1 + g * g + s * (g + 1) ** 2 / 2 + a * (g - 1) ** 2 / 2

        self.assertAlmostEqual(
            axes.two_axis(s, a, IDEAL, gx, gp), 2 / math.sqrt(q(gx) * q(gp)), places=14
        )

    def test_polynomial_and_enclosure(self):
        _, recs = gain.load()
        for _, bob, xi in gain.B:
            optics = gain.opt(bob)
            for _, _, _, pair in recs:
                s, a = base.input_pair(pair, xi)
                c = gain.qpoly(s, a, optics)
                for l, h in ((0.0, 2.0), (0.7, 1.1), (1.2, 1.9)):
                    lo, hi = axes.span(c, l, h)
                    for i in range(21):
                        g = l + (h - l) * i / 20
                        for axis in "xp":
                            q = 1 + victor_variance(s, a, optics, g, axis)
                            self.assertGreaterEqual(q, lo)
                            self.assertLessEqual(q, hi)
                            self.assertAlmostEqual(q, gain.qat(c, g), places=12)

    def test_feasible_not_falsely_excluded(self):
        # Same vacuum polynomial on every point gives a real common solution.
        result = axes.exclude([dict(key="square@0", paper=0.5, c=(2.0, 0.0, 2.0))])
        self.assertEqual(result["status"], "feasible")
        self.assertLessEqual(result["witness"]["max_abs_delta"], base.TOL)

    def test_baselines_and_exclusion(self):
        m, rows = axes.calculate()
        old, oldrows = base.calculate()
        self.assertEqual(rows, oldrows)
        self.assertEqual(m["baseline"], old["baseline"])
        self.assertEqual(len(rows), 62)
        self.assertEqual(
            [x["unity_passed"] for x in m["shared_unequal_gain"].values()], [2, 8, 8, 9]
        )
        for case in m["shared_unequal_gain"].values():
            self.assertEqual(case["status"], "excluded")
            self.assertEqual(case["pending"], 0)
            self.assertTrue(case["tail_excluded"])
        self.assertFalse(m["axes_input"]["independent_readings_available"])
        self.assertFalse(m["paper_reproduced"])

    def test_budget_not_called_exclusion(self):
        _, recs = gain.load()
        r = axes.exclude(axes.prepare(recs, True, 0.972), limit=1)
        self.assertEqual(r["status"], "unresolved")
        self.assertGreater(r["pending"], 0)

    def test_cli_deterministic_lf(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = []
            for name in ("a", "b"):
                dest = Path(tmp) / name / "metrics.json"
                subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(ROOT / "scripts/zhang_axes.py"),
                        "--output",
                        str(dest),
                    ],
                    check=True,
                    capture_output=True,
                )
                raw = dest.with_name("comparison.csv").read_bytes()
                self.assertNotIn(b"\r", raw)
                self.assertEqual(
                    len(list(csv.DictReader(raw.decode().splitlines()))), 62
                )
                results.append((dest.read_bytes(), raw))
            self.assertEqual(*results)


if __name__ == "__main__":
    unittest.main()
