import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/w_reflectivity.py"
spec = importlib.util.spec_from_file_location("w_reflectivity", SCRIPT)
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class ReflectivityTests(unittest.TestCase):
    def test_endpoint_constraints_and_finite_probabilities(self):
        for R in (0.1, 0.3, 0.6):
            for eta in (0, 0.01, 0.25, 0.5, 0.55, 0.99, 1):
                delta, error, f = w.evaluate(R, eta)
                self.assertLess(error, 1e-12)
                self.assertAlmostEqual(delta, w.minimum(R, eta), places=12)
                self.assertAlmostEqual(sum(f), 1.0, places=12)
                self.assertGreaterEqual(delta, -1e-12)
                self.assertLessEqual(delta, 0.75 + 1e-12)

    def test_old_fixed_reflectivity_matches_saved_constructed_values(self):
        import csv

        with w.OLD.open(newline="") as stream:
            rows = [
                r
                for r in csv.DictReader(stream)
                if r["stage"] == "output"
                and r["mode"] == "eq30"
                and r["cut"] == "2+2"
                and r["arm"] == "1"
            ]
        self.assertEqual(len(rows), 12)
        for row in rows:
            fig, R = int(row["figure"]), float(row["R"])
            eta = 0.5 if fig == 11 else 0.55
            expected = float(row["constructed_delta"])
            self.assertAlmostEqual(w.evaluate(R, eta)[0], expected, places=12)

    def test_intervals_include_valid_boundary_values(self):
        for fig, R, paper in ((11, 0.1, 0.40624935), (12, 0.1, 0.35973634)):
            spans = w.intervals(R, paper)
            self.assertTrue(spans)
            for lo, hi in spans:
                self.assertLessEqual(lo, hi)
                for eta in (lo, hi):
                    self.assertLessEqual(
                        abs(w.evaluate(R, eta)[0] - paper), 0.020000001
                    )

    def test_inverse_matches_constructed_minimum(self):
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            data = w.run(Path(d) / "metrics.json")
        self.assertEqual(len(data["records"]), 12)
        for row in data["records"]:
            spans = row["eta_intervals"]
            R = row["R"]
            for eta in [j / 200 for j in range(201)]:
                delta, error, _ = w.evaluate(R, eta)
                self.assertLess(error, 1e-12)
                self.assertAlmostEqual(delta, w.minimum(R, eta), places=12)
                self.assertEqual(
                    abs(delta - row["paper_delta"]) <= w.TOL,
                    any(l <= eta <= h for l, h in spans),
                )
            for bound in (x for span in spans for x in span if 0 < x < 1):
                self.assertAlmostEqual(
                    abs(w.evaluate(R, bound)[0] - row["paper_delta"]), w.TOL, places=12
                )
        g, h = data["groups"].values()
        self.assertFalse(
            w.intersect(g["common_eta_intervals"], h["common_eta_intervals"])
        )
        for group in (g, h):
            self.assertEqual(group["old_fixed_within"], 1)
            self.assertTrue(
                any(
                    lo <= group["example_eta"] <= hi
                    for lo, hi in group["common_eta_intervals"]
                )
            )


if __name__ == "__main__":
    unittest.main()
