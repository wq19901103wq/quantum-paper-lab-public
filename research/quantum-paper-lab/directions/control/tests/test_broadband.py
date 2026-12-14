"""Compare the vector reference, exact half-width roots and printed estimates."""
from math import sqrt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import broadband as bb
from broadband_direct import direct


class BroadbandTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curves, cls.body, cls.metrics = bb.evaluate(bb.archived())

    def test_axes_and_curves(self):
        self.assertEqual(len(self.curves), 1049)
        for fig, count in zip((5, 6, 7), (291, 398, 285)):
            data = [r for r in self.curves if r["series"] == fig]
            self.assertEqual(sum(r["model"] == "quantum" for r in data), count)
            self.assertEqual(len(data), count+25)
            for e in (0., *bb.PUMPS):
                group = [r for r in data if r["epsilon"] == e]
                self.assertEqual((group[0]["x"], group[-1]["x"]), (-6., 6.))
                self.assertTrue(all(a["x"] < b["x"] for a, b in zip(group, group[1:])))
                for r in group:
                    half_width = (.350107 if e else .5)*.3/(353.031-77.5353)
                    self.assertAlmostEqual(r["tolerance"], half_width)
                    self.assertLessEqual(abs(r["paper"]-r["calculated"]), half_width)
                    if not e:
                        self.assertAlmostEqual(r["calculated"], .5)
        self.assertTrue(self.metrics["checks"]["figures"])
        self.assertTrue(self.metrics["checks"]["equations"])

    def test_closed_form_widths(self):
        # Swap: 2z/(1+z**2) = 1/F - 1, z = B/A in [0,1].
        c = 1/.51-1
        small = c/(1+sqrt(1-c*c))
        widths = [r for r in self.body if r["model"] == "bandwidth"]
        self.assertEqual(len(widths), 10)
        for row in widths:
            e = row["x"]
            z = c if row["series"] == 5 else small
            self.assertAlmostEqual(row["calculated"], 2*sqrt(4*e/(1-z)-(1+e)**2), delta=1e-10)
        self.assertTrue(self.metrics["checks"]["narrower"])
        self.assertEqual([(r["series"], r["x"]) for r in widths if r["within"]], [(6, .4)])

    def test_peak_and_losses(self):
        for e in bb.PUMPS:
            self.assertAlmostEqual(bb.simulate(5, e, 0.)[0], .5+e/(1+e**2), delta=1e-12)
            self.assertLess(bb.simulate(7, e, 0.)[0], bb.simulate(5, e, 0.)[0])
        self.assertTrue(self.metrics["checks"]["peak"])
        for v in ("Vx", "Vp", "F"):
            self.assertTrue(self.metrics["checks"][v])

    def test_frequency_units(self):
        # The given 1.1 MHz is already Omega/(2*pi).
        w = next(r for r in self.body if r["model"] == "omega")
        self.assertAlmostEqual(w["calculated"], 396/790)
        self.assertFalse(w["within"])
        self.assertGreater(direct(.77, w["calculated"], .9, .97)[2], .8155)

    def test_grid_does_not_override_continuous_results(self):
        rows = bb.grid_diagnostic()
        self.assertEqual(len(rows), 10)
        for row in rows:
            self.assertGreaterEqual(row["last_f"], .51)
            self.assertLess(row["next_f"], .51)
            self.assertEqual(row["width"], row["paper"])
        self.assertFalse(self.metrics["checks"]["bandwidth"])
        self.assertFalse(self.metrics["paper_reproduced"])
