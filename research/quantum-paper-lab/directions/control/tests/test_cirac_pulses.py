import csv
import tempfile
import unittest
from pathlib import Path

from scripts import cirac_pulses as cp


class CiracTest(unittest.TestCase):
    def test_drive(self):
        line = ((-5., 0.), (.25, .25))
        self.assertAlmostEqual(cp.pulse(-1e-10), 1.)
        self.assertEqual(cp.drive(line, "field")(-4), -.25)
        self.assertEqual(cp.drive(line, "intensity")(-4), -.5)
        self.assertEqual(cp.drive(line, "positive")(-4), .25)
        self.assertEqual(cp.gap(((-1,0,1),(0,1,0)),0,1), 0)

    def test_protocol(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            data = cp.run(out)
            with out.with_name("comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 15*666)
        self.assertTrue(data["theory"]["ideal"])
        for value,target in zip(data["theory"]["center"], (.25,.25,.5)):
            self.assertAlmostEqual(value,target,places=10)
        self.assertEqual([data[k]["passed"] for k in ("signed","magnitude","power")],
                         [False, True, False])
        for mode in ("theory","field","positive","intensity"):
            self.assertFalse(any(data[mode][k]["passed"] for k in cp.NAMES))
        robust = data["robust"]
        for name, low, high in (("P1", .20, .28), ("Pa", .48, .52)):
            a, b = robust["center_boxes"][name]
            self.assertTrue(low <= a <= b <= high)
        self.assertGreater(robust["floor"] - robust["nearest_sample_bound"], .005)
        sampling = data["sampling"]
        self.assertTrue(robust["low"] < sampling["zero"] < robust["high"])
        self.assertLess(sampling["bound"], sampling["with_x_rounding"])
        self.assertLess(sampling["with_x_rounding"], sampling["paper"] - .005)
        self.assertEqual(sum(v["passed"] for k,v in data.items() if k.startswith("loss_")),3)
