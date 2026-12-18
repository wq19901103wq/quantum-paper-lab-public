import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "birnbaum_delay_area.py"
spec = importlib.util.spec_from_file_location("area", SCRIPT)
area = importlib.util.module_from_spec(spec)
spec.loader.exec_module(area)


class AreaTests(unittest.TestCase):
    def test_crossing_and_crosspoint_area(self):
        t = [0.0, 2.0, 4.0]
        y = [0.0, 2.0, 0.0]
        c = area.crossings(t, y)
        self.assertEqual([x["direction"] for x in c], ["上穿", "下穿"])
        self.assertEqual([x["time_ns"] for x in c], [1.0, 3.0])
        z = area.integral(t, y, 0.0, 4.0)
        self.assertAlmostEqual(z["正面积_ns"], 1.0)
        self.assertAlmostEqual(z["负面积_ns"], 1.0)

    def test_plateau_and_endpoint(self):
        self.assertEqual(
            area.crossings([0.0, 2.0, 4.0, 6.0], [0.0, 1.0, 1.0, 2.0])[0]["plateau_ns"],
            [2.0, 4.0],
        )
        self.assertEqual(area.crossings([0.0, 2.0, 4.0], [1.0, 0.5, 1.0]), [])
        self.assertEqual(
            area.integral([0.0, 2.0], [1.0, 1.0], 0.0, 2.0),
            {"正面积_ns": 0.0, "负面积_ns": 0.0, "净面积_ns": 0.0},
        )

    def test_envelope_and_total_area(self):
        for name in ["reference.csv", "comparison.csv"]:
            t, y = area.read_curve(area.BASE / name)
            z = area.summarize(t, y)
            neg = z["全程面积"]["负面积_ns"]
            self.assertTrue(38 < neg < 40)
            self.assertAlmostEqual(neg, z["首段面积"]["负面积_ns"])
            self.assertAlmostEqual(
                z["全程面积"]["净面积_ns"],
                sum(a + b - 2 for a, b in zip(y, y[1:])),
                places=9,
            )
            for key in ["首段面积半线宽界", "全程面积半线宽界"]:
                lo, hi = z[key]["负面积_ns"]
                self.assertLess(lo, neg)
                self.assertLess(neg, hi)
            self.assertEqual(len(z["上/下穿"]), 1)
            self.assertLess(abs(z["首个反聚束段_ns"] - 80), 0.03)

    def test_archived_grids(self):
        t, y = area.read_curve(area.BASE / "reference.csv")
        self.assertEqual((len(t), t[0], t[-1]), (501, 0.0, 1000.0))
        self.assertEqual(len(y), 501)


if __name__ == "__main__":
    unittest.main()
