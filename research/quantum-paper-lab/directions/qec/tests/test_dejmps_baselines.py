import csv
from itertools import product
from math import prod
from fractions import Fraction as F
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import dejmps_baselines as model


class Baselines(unittest.TestCase):
    def test_variable_block(self):
        # Bell integers 2*x+z. The target phase toggles each source phase.
        for f in (F(1, 4), F(1, 2), F(11, 20), F(3, 4), F(1)):
            weights = (f,) + ((1-f)/3,)*3
            for k in range(1, 6):
                success = good = F(0)
                for labels in product(range(4), repeat=k+1):
                    if sum(x >> 1 for x in labels) % 2:
                        continue
                    weight = prod(weights[x] for x in labels)
                    success += weight
                    if labels[0] == (labels[-1] & 1):
                        good += weight
                self.assertEqual(model.block(f, k),
                                 (success, k*success/(k+1), good/success))
        self.assertEqual(model.block(F(1, 2), 2)[2], F(3, 7))
        bounds = model.near_boundary()
        self.assertEqual(bounds["variable_upper"], 25.195658)
        self.assertEqual(bounds["pair_upper"], 30.234789)

    def test_rotations(self):
        state = model.werner(F(11, 20))
        a, b, c, d = state
        triplet = (2*b*c, b*b+c*c, 2*a*d)
        x, y, z = triplet
        rotations = [(z, y, x), (y, x, z), (x, z, y)]
        mean = tuple(sum(col)/3 for col in zip(*rotations))
        self.assertEqual(model.raw(state, "corrected")[1:], mean)
        self.assertEqual(model.raw(state, "four")[1:],
                         tuple((v+3*m)/4 for v, m in zip(triplet, mean)))
        self.assertNotEqual(mean, model.raw(state, "four")[1:])
        self.assertEqual(model.raw(state, "Bx")[1:], triplet[::-1])

    def test_permutations(self):
        self.assertEqual(model.conjugacies("Bx"), [(0, 3, 2, 1)])
        for rule in ("four", "corrected"):
            self.assertEqual(model.conjugacies(rule), [])

    def test_four_trapped_near_boundary(self):
        state = model.werner(F(501, 1000))
        for _ in range(2):
            out = model.raw(state, "four")
            state = tuple(x/sum(out) for x in out)
        lo, hi, top = F(21, 100), F(225, 1000), F(502, 1000)
        self.assertTrue(F(1, 2) < state[0] <= top and lo <= state[3] <= hi)
        pmin = F(1, 2)+2*lo**2
        pmax = F(1, 2)+2*(top+hi-F(1, 2))**2
        self.assertLess(1-2*lo, pmin)
        self.assertGreaterEqual((1-top+lo/pmax)/4, lo)
        self.assertLessEqual((F(1, 2)+2*top*hi/pmin)/4, hi)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = model.run(Path(tmp)/"metrics.json")
            with (Path(tmp)/"comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 165)
        for key, count in (("figure1", 121), ("figure2", 11)):
            self.assertEqual(data[key]["matched"], count)
            self.assertEqual(data[key]["points"], count)
        for key in ("gate_error", "grid_error"):
            self.assertLessEqual(data[key], model.TOL)
        self.assertEqual(data["basin"], dict(hits=22100, latest=19, decreased=8006,
                                             escaped=0, boundary_max_error=0))
        for row in rows:
            self.assertAlmostEqual(float(row["Bx_ratio"]), 1., delta=model.TOL)
            for de, bx in zip("ABCD", ("singlet", "PsiP", "PhiM", "PhiP")):
                self.assertAlmostEqual(float(row[de]), float(row["Bx_"+bx]), delta=model.TOL)
        end = next(r for r in rows if r["initial"] == "0.55" and r["round"] == "10")
        self.assertAlmostEqual(float(end["four_ratio"]), 3.5829965844003)
        self.assertAlmostEqual(float(end["fig2_value"]), 1024*float(end["retained"]))
        self.assertFalse(data["paper_reproduced"])
