"""Units, interval enclosure, archive agreement and reproducible outputs."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import dejmps_units as units


class UnitsTests(unittest.TestCase):
    def test_units_and_endpoints(self):
        for a in (0.5, 0.501, 0.51, 0.55, 0.95, 1):
            row = units.point(a)
            self.assertAlmostEqual(row["apparent"], 1024*row["ratio"], places=10)
            self.assertAlmostEqual(row["ratio"],
                                   row["deutsch_yield"]/row["bennett_yield"], places=12)
        self.assertEqual(units.point(1)["ratio"], 1)
        self.assertEqual(units.point(1)["deutsch_yield"], 1/1024)
        self.assertAlmostEqual(units.point(.5)["ratio"], .6525713575532333, places=12)

    def test_outward_enclosure_and_derivative(self):
        for a in (.5, .51, .55, .95, 1):
            lo, hi = max(.5, a-1e-9), min(1, a+1e-9)
            bound = units.enclosure(lo, hi)
            for x in (lo, (lo+hi)/2, hi):
                self.assertLessEqual(bound.lo, units.point(x)["apparent"])
                self.assertGreaterEqual(bound.hi, units.point(x)["apparent"])
        for a in (.51, .96):
            dual = units.enclosure(a-1e-9, a+1e-9, derivative=True)
            finite = (units.point(a+1e-7)["apparent"]-
                      units.point(a-1e-7)["apparent"])/2e-7
            self.assertLess(dual.derivative.lo, finite)
            self.assertGreater(dual.derivative.hi, finite)

    def test_complete_run(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"metrics.json"
            result = units.run(output)
            self.assertEqual(len(result["roots"]), 3)
            self.assertEqual(len(result["intervals"]), 2)
            self.assertEqual(result["intervals"][-1][-1], 1)
            self.assertLess(result["archive_max_abs_difference"], 1e-12)
            for root in result["roots"]:
                lo, hi = map(float, root["bracket"])
                self.assertLess(hi-lo, 1e-13)
                self.assertAlmostEqual(units.point(root["initial"])["apparent"],
                                       root["target"], places=7)
            raw = output.read_bytes()
            self.assertNotIn(b"elapsed", raw)
            self.assertNotIn(folder.encode(), raw)
            self.assertEqual(json.loads(raw), result)
            self.assertNotIn(b"\r", output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
