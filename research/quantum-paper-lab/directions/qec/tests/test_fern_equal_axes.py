import csv
import json
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from scripts import fern_equal_axes as fern


class EqualAxes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"out"/"metrics.json"
            fern.run(path)
            cls.data = json.loads(path.read_text())
            cls.csv = path.with_name("comparison.csv").read_bytes()

    def test_prints(self):
        self.assertNotIn(b"\r", self.csv)
        self.assertTrue(self.csv.endswith(b"\n"))
        rows = list(csv.DictReader(self.csv.decode().splitlines()))
        self.assertEqual(len(rows), 9)
        self.assertEqual([r["metric"] for r in rows if r["passed"] == "True"],
                         ["25x", "15z", "b", "theta"])
        for r in rows:
            tol = D("5e-6" if r["metric"] == "C" else "5e-7")
            self.assertEqual(D(r["tolerance"]), tol)
            self.assertLess(abs(D(r["value"])-D(r["paper"])-D(r["delta"])), D("1e-26"))
            self.assertEqual(str(abs(D(r["delta"])) <= tol), r["passed"])
        self.assertLess(abs(D(rows[-2]["value"])-D(self.data["b3"])), D("1e-18"))
        self.assertAlmostEqual(float(self.data["threshold_gap"]), .065776010216, 12)
        x, z = map(float, self.data["nine_printed_xz"])
        self.assertAlmostEqual(x, .729723333150, 11)
        self.assertAlmostEqual(z, .900297569566, 11)

    def test_print_intervals_by_pauli_enumeration(self):
        for row in self.data["comparison"][:4]:
            name = row["metric"]
            a = int(name[:2])//5
            axis = 0 if name.endswith("x") else 2
            for side in (-1, 1):
                t = float(row["paper"])+side*5e-7
                p = fern.pauli.from_bloch((t, 1., t))
                out = fern.pauli.bloch(fern.pauli.recursion(p, a, 5))
                self.assertEqual(out[axis] > t, side == 1 and row["passed"])

    def test_boundary_and_sign(self):
        for code, axis in (("15", 0), ("25", 2)):
            rows = self.data["samples"][code]
            self.assertEqual(len(rows), 116)
            self.assertLess(max(r["enumeration_error"] for r in rows), 2e-12)
            for r in rows:
                self.assertLessEqual(D(r["residual"]), D("1e-12"))
            for sign in (1, -1):
                critical = [r for r in rows if 0 < sign*float(r["target"][axis]) < 1]
                self.assertEqual(len(critical), 4)
                for r in critical:
                    self.assertEqual(D(r["target"][axis]), D(r["t"]))
                    self.assertEqual(D(r["target"][1]), 0)
                    self.assertEqual(D(r["target"][2-axis]), 0)
                for r in rows:
                    if float(r["t"]) == sign*.95:
                        self.assertEqual(list(map(int, r["target"])), [sign, 1, sign])

    def test_higher_root_retains_only_one_perfect_axis(self):
        for code, low in (("15", 0), ("25", 2)):
            high = 2 - low
            rows = [r for r in self.data["samples"][code]
                    if 0 < abs(D(r["target"][high])) < 1]
            self.assertEqual(len(rows), 8)
            for row in rows:
                t = D(row["t"])
                target = list(map(D, row["target"]))
                self.assertEqual(target[low], D(1).copy_sign(t))
                self.assertEqual(target[high], t)
                self.assertEqual(target[1], t.copy_abs())
                self.assertGreater(1 - abs(t), D("1e-2"))

    def test_joint_and_finite(self):
        def first(code, t, y):
            return next(float(r["identity"]["1"]) for r in self.data["samples"][code]
                        if float(r["t"]) == t and float(r["y"]) == y)
        self.assertGreater(first("15", .86, .86), first("15", .86, 1))
        self.assertGreater(first("15", .92, 1), first("25", .92, 1))
        self.assertLess(first("15", .99, 1), first("25", .99, 1))
        for a in (3, 5):
            x, y, z = fern.step(a, .82, .82*.71, .71)
            self.assertAlmostEqual(y, x*z)
            self.assertNotAlmostEqual(fern.step(a, .82, .8, .71)[1], x*z)
