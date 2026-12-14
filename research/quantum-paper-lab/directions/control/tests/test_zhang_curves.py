"""Independent checks of the digitization and Figs. 2–5 signal model."""
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zhang_curves as z
sys.path.pop(0)


class CurveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = z.compare(z.read_vertices())
        cls.summary = z.summarize(cls.groups)

    def test_source_counts_and_axis_orientation(self):
        self.assertEqual(len(self.groups), 15)
        for (fig, label), rows in self.groups.items():
            self.assertEqual(len(rows), {2: 601, 3: 601, 4: 301, 5: 500}[fig])
            self.assertTrue(all(a["x"] < b["x"] for a, b in zip(rows, rows[1:])))
        self.assertAlmostEqual(z.rescale(169.75, z.AXES[5][1]), 2.95)
        self.assertAlmostEqual(z.rescale(338.5, z.AXES[5][0]), 4)
        self.assertAlmostEqual(self.groups[3, "Ideal"][-1]["paper"], .9051819184)

    def test_bad_archive_and_unexpected_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / z.SOURCES[2][0]
            path.write_bytes(b"truncated")
            with self.assertRaises(ValueError):
                z.read_vertices(path)
            with self.assertRaises(ValueError):
                list(z.extract_eps(path.parent))
        with self.assertRaises(ValueError):
            z.compare([[3, "Ideal", 10, 20]] * 2)

    def test_splitter_and_ideal_limits(self):
        for db in (0, 2, 5, 10):
            s = 10**(-db / 10)
            self.assertAlmostEqual(z.predict(3, "Ideal", db), 1/(1+s))
            r = math.sqrt(.99)
            v = 2 - r*r + ((1+r)**2*s + (1-r)**2/s)/2
            self.assertAlmostEqual(z.predict(2, "Victor ideal", db, z.SPLITTER), 10*math.log10(v))
            self.assertAlmostEqual(z.predict(3, "Ideal", db, z.SPLITTER), 2/(1+v))
            for label in ("Alice ideal", "Victor nonideal", "Alice nonideal"):
                self.assertEqual(z.predict(2, label, db), z.predict(2, label, db, z.SPLITTER))

    def test_phase_units_period_and_linear_mixing(self):
        baseline = 1 + 2*10**(-.3)
        self.assertAlmostEqual(z.phase_noise(.17, 0), 10*math.log10(baseline))
        for deg in (2, 4, 6):
            self.assertAlmostEqual(z.phase_noise(math.pi/2, deg), z.phase_noise(0, 0))
            self.assertAlmostEqual(z.phase_noise(.82, deg), z.phase_noise(.82 + math.pi, deg))
            mid = baseline + (math.pi*deg/180)**2 * (10**.7 - 10**(-.3))
            self.assertAlmostEqual(z.phase_noise(math.pi/4, deg), 10*math.log10(mid))

    def test_phase_extrema(self):
        for item, expected in zip(self.summary["curves"][-4:], (0, .023985, .094329, .209598)):
            self.assertAlmostEqual(item["paper_range_db"], expected, places=6)
            self.assertLess(abs(item["range_delta_db"]), .00022)
        self.assertTrue(self.summary["curves"][-1]["text_passed"])

    def test_inverse_efficiency_roundtrip(self):
        cases = self.summary["diagnostic_iv_d"]
        for name, overlap in (("detector_only", 1), ("detector_then_epr_overlap", .985)):
            case = cases[name]
            for point in case["inputs"]:
                recovered = 1+(10**(point["inferred_db"]/10)-1)*.972**2*.988/overlap**2
                self.assertAlmostEqual(10*math.log10(recovered), point["measured_db"])
                self.assertEqual(point["passed"], overlap < 1)
            self.assertEqual(case["passed"], overlap < 1)
        # Fidelity alone cannot distinguish the two models.
        self.assertLess(abs(cases["detector_only"]["fidelity_delta"]), .005)
        self.assertGreater(abs(cases["detector_only"]["noise_delta_db"]), .07)

    def test_first_run_and_followup_are_separate(self):
        self.assertFalse(self.summary["paper_reproduced"])
        self.assertEqual(self.summary["totals"], dict(vertices=7111, passed=6380, curves_passed=13,
                         visual_passed_fig2_to_4=5111, passed_with_splitter=7111))
        for key, passed in zip(z.DIAGNOSTIC, (255, 216)):
            rows = self.groups[key]
            self.assertEqual(sum(r["passed"] for r in rows), passed)
            self.assertTrue(all(r["passed_99"] for r in rows))
            self.assertFalse(rows[-1]["passed"])

    def test_published_metrics(self):
        stored = json.loads(z.REFERENCE.with_name("metrics.json").read_text(encoding="utf-8"))
        self.assertEqual(self.summary["totals"], stored["totals"])
        for item, original in zip(self.summary["curves"], stored["curves"]):
            self.assertEqual(item["curve"], original["curve"])
            self.assertEqual(item["passed"], original["passed"])
            self.assertAlmostEqual(item["worst"]["delta"], original["worst"]["delta"])


if __name__ == "__main__":
    unittest.main()
