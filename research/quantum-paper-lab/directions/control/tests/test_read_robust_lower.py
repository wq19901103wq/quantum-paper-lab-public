import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_robust_lower as ref


class ContourTests(unittest.TestCase):
    def test_vertical_limits_and_reversed_edge(self):
        contour = list(ref.outline("M 120 201.692 L 180 201.692 L 180 144.859 L 120 144.859 L 120 201.692"))
        self.assertEqual(ref.interval(contour, 0), (.95, 1.))
        self.assertEqual(ref.interval(contour, 20), ("", ""))

    def test_ambiguous_and_clipped(self):
        def edge(y):
            return [(90., y), (200., y)]
        for ys in ((145,), (145, 155, 172, 180), (142, 150), (146, 204)):
            self.assertEqual(ref.interval([edge(y) for y in ys], 0), ("", ""))
        self.assertEqual(ref.interval([edge(y) for y in (145, 160, 160, 160)], 0),
                         ref.interval([edge(145), edge(160)], 0))
        with self.assertRaises(ValueError):
            list(ref.outline("M 1 2 L 3 4"))

    def test_nonmonotone_cubic(self):
        # x(t)=6t(1-t); the vertical line x=1.125 crosses at t=.25,.75.
        parts = list(ref.split([(0, 0), (2, 1), (2, 2), (0, 3)]))
        self.assertEqual(len(parts), 2)
        ys = sorted(ref.ordinate(p, 1.125) for p in parts)
        self.assertAlmostEqual(ys[0], .75)
        self.assertAlmostEqual(ys[1], 2.25)

    def test_archive(self):
        with (ROOT/"results/robust-lower-20261215/reference.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["scheme"], int(r["MHz"])) for r in rows],
                         [(s, x) for s in "345" for x in range(-22, 50)])
        for r in rows:
            self.assertEqual(bool(r["low"]), bool(r["high"]))
            if r["low"]:
                self.assertTrue(.947 <= float(r["low"]) < float(r["high"]) <= 1.003)
        self.assertEqual([sum(bool(r["low"]) for r in rows if r["scheme"] == s)
                          for s in "345"], [41, 42, 50])


if __name__ == "__main__":
    unittest.main()
