import csv
from decimal import Decimal, ROUND_HALF_EVEN
from fractions import Fraction
import json
from pathlib import Path
from subprocess import run
import sys
import tempfile
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC/"scripts"))
import shor_chart as chart
import shor_display as display
import shor_grid_conflict as grids
import shor_smolin as model


class ChartTest(unittest.TestCase):
    def test_ties_and_neighbours(self):
        for n, target in ((809650, 8096), (809950, 8100), (810850, 8108)):
            self.assertEqual(display.display(n), target)
            self.assertEqual(display.display(n-1), n//100)
            self.assertEqual(display.display(n+1), n//100+1)
        self.assertEqual(format(0.809950, ".4f"), "0.8099")

    def test_discrete_candidates(self):
        data = grids.read()
        seven = display.recover({k: data[k] for k in display.SEVEN})
        all_rows = display.recover(data)
        self.assertEqual(all_rows["closed_points"], [(50, 0), (60, 10), (100, 50)])
        self.assertEqual(seven["closed_points"], [(50, 0), (60, 10), (80, 50), (100, 50)])
        for result in (seven, all_rows):
            self.assertFalse(result["unresolved_regions"])
            self.assertEqual(result["even_candidates"], [(60, 10)])
        self.assertGreater(display.recover({k: v for k,v in data.items() if k != 6})
                           ["unresolved_regions"], 0)

    def test_rounding_assumption_is_material(self):
        exclusion = chart.fixed_fraction()
        self.assertEqual(set(exclusion["excluded"]), set(range(1, 35)))
        self.assertEqual(exclusion["excluded"][10]["conflict"], {10: [6], 11: [6]})
        self.assertEqual(exclusion["maximum"], 13)

    def test_axis_bounds(self):
        self.assertRaises(ValueError, chart.step_interval, [(100, 100), (2032, 880)])
        lo, hi = chart.step_interval([(891, 19087)]+[(2033, 880)])
        self.assertLess(lo, Fraction(43, 10000))
        self.assertGreater(hi, Fraction(43, 10000))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            run([sys.executable, "-B", str(QEC/"scripts/shor_chart.py"),
                 "--output", str(out/"metrics.json")], check=True)
            metrics = json.loads((out/"metrics.json").read_text())
            def rows(name):
                with (out/name).open() as file:
                    return list(csv.DictReader(file))
            table = rows("display.csv")
            self.assertEqual(len(table), 14)
            self.assertEqual([int(r["k"]) for r in table if r["tie"] == "True"], [5, 6, 14])
            for (k,p), r in zip(model.TABLE_II, table, strict=True):
                self.assertEqual(int(r["k"]), k)
                first = Decimal(r["first"])
                self.assertEqual(first-Decimal(r["previous"]), Decimal("0.000060"))
                self.assertEqual(first.quantize(Decimal(".0001"), rounding=ROUND_HALF_EVEN),
                                 Decimal(str(p)))
                self.assertLess(float(r["previous_rate"]), 0)
                self.assertGreater(float(r["first_rate"]), 0)
            self.assertEqual(metrics["table_matches"], dict(root=9,lower=4,upper=10,secant=9))
            self.assertEqual(metrics["table_display"]["other_seven"], 7)
            self.assertEqual(metrics["table_display"]["matched"], 14)
            self.assertEqual(metrics["table_display"]["sensitivity"],
                             dict(half_up=12, half_down=13, binary_format=13,
                                  shift_minus=12, shift_plus=12))
            self.assertEqual(metrics["positive_nodes"], 202)
            self.assertEqual(metrics["predecessors"], 4)
            self.assertLess(metrics["max_rate_difference"], 1e-12)
            for lo, hi in metrics["step_intervals"].values():
                self.assertLess(lo, .0001)
                self.assertGreater(hi, .0001)
            self.assertEqual(len(rows("nodes.csv")), 206)
            points = rows("figure.csv")
            self.assertEqual(len(points), 832)
            self.assertEqual(sum(r["same_x"] == "True" for r in points), 609)
            self.assertEqual(sum(r["no_outside"] == "True" for r in points), 662)
            for k in range(1, 8):
                subset = [r for r in points if int(r["k"]) == k]
                positions = [float(r["position"]) for r in subset]
                self.assertTrue(all(a < b for a,b in zip(positions, positions[1:])))
                self.assertLessEqual(max(float(r["nearest"]) for r in subset), 2)
            self.assertTrue(metrics["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
