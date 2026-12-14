import csv
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import zhang_pump as zp


class PumpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = zp.coordinates(csv.DictReader(zp.checked(zp.REFERENCE, zp.DIGEST)))
        cls.rows = zp.compare(cls.data)

    def counts(self, prefix, model):
        rows = [r for r in self.rows if r["series"].startswith(prefix) and r["model"] == model]
        return sum(r["within"] for r in rows), len(rows)

    def test_reference_and_power(self):
        with self.assertRaises(ValueError):
            zp.checked(zp.REFERENCE, "bad")
        with self.assertRaises(ValueError):
            zp.by_power([(1.03, 4), (.99, 5)])
        losses = self.data[7, "loss"]
        self.assertEqual(len(losses), 13)
        for x, y in losses:
            self.assertAlmostEqual(zp.interpolate(losses, x), y)
        self.assertAlmostEqual(zp.interpolate([(0, 3), (2, 7)], 3), 9)

    def test_gain_boundary(self):
        self.assertAlmostEqual(zp.normalized(25, 0, .025), .5)
        with self.assertRaises(ValueError):
            zp.normalized(101, 0, .025)
        self.assertEqual(zp.pump_db(0, .004, True), (0., 0.))
        self.assertEqual(self.counts("8_gain", "0.021"), (4, 33))
        self.assertEqual(self.counts("8_gain_clipped", "0.021"), (0, 1))
        self.assertEqual(self.counts("10_", "HWHM"), (0, 16))

    def test_vacuum_and_gain(self):
        # With no entanglement the two interference terms cancel.
        for g in (-3, 0, 5):
            for signal in (0, 7, 24.8):
                power = 10**(g/10)
                excess = 2/(.994**2*.988) + 10**(signal/10)-1
                for upstream in (False, True):
                    attenuation = .985**2*.988 if upstream else 1
                    self.assertAlmostEqual(10**(zp.signal_db(g, signal, upstream)/10),
                                           1+power*attenuation*excess)
        self.assertEqual(self.counts("15_classical", "balanced"), (15, 15))
        self.assertEqual(self.counts("15_", "balanced"), (26, 204))
        self.assertEqual(self.counts("15_", "before_detection"), (189, 189))

    def test_fidelity_single_condition(self):
        for key, pair in {"Bob-0.972": (1, 1), "Bob-0.99": (7, 1),
                          "Victor-0.972": (7, 1), "Victor-0.99": (2, 7)}.items():
            for name, n in zip(("square", "triangle"), pair):
                self.assertEqual(self.counts("19_"+name, key), (n, 7))
        self.assertEqual(self.counts("19_circle", "offline"), (4, 6))
        self.assertEqual([round(r["x"]) for r in self.rows
                          if r["model"] == "offline" and not r["within"]], [0, 37])


if __name__ == "__main__":
    unittest.main()
