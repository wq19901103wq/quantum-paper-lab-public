"""Recheck the projection and the published coordinates without the source tar."""
import csv
from decimal import Decimal, localcontext
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/bravyi-kitaev-20261213"
sys.path.insert(0, str(ROOT / "scripts"))
from bravyi_kitaev import distill, fifteen_to_one, five_to_one, weight_sums
from bravyi_kitaev_compare import GRID, PANELS, analyze, paper


class DistillationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.channels = {"T": five_to_one(), "H": fifteen_to_one()}
        cls.record = json.loads((OUT / "metrics.json").read_text())

    def test_input_patterns(self):
        # Five-qubit projector, including the final interchange of T0 and T1.
        good = np.array([1, 0, 0, 5, 0, 0]) / 6
        np.testing.assert_allclose(weight_sums(self.channels["T"]), [good, good[::-1]],
                                   atol=1e-14, rtol=0)
        # Independent parity test for all 2^15 strings. Accepted columns have
        # probability one only when ALL corrected Z syndromes are included.
        expected = np.zeros((2, 1 << 15))
        for u in range(1 << 15):
            syndrome = 0
            for j in range(15):
                if u & (1 << j):
                    syndrome ^= j + 1
            if not syndrome:
                expected[u.bit_count() % 2, u] = 1
        np.testing.assert_allclose(self.channels["H"], expected, atol=1e-14, rtol=0)

    def test_full_grid(self):
        with (OUT / "comparison.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 400)
        for name, (file, x0, ymax, eq) in PANELS.items():
            section = [r for r in rows if r["series"] == name]
            def column(key):
                return np.array([float(r[key]) for r in section])
            np.testing.assert_array_equal(column("epsilon"), GRID)
            self.assertTrue(np.all(column("equation") == eq))
            ps, err = distill(weight_sums(self.channels[name[0]]), GRID)
            sim = err if name.endswith("error") else ps
            for ref in (column("simulation"), column("formula"), paper(GRID)[name]):
                np.testing.assert_allclose(sim, ref, atol=1e-12, rtol=0)
            if not file:
                self.assertTrue(all(not r["figure"] for r in section))
                continue
            x = x0 + (6962 - x0) * GRID * 2
            figure = (column("y") - 280) * ymax / 4592
            np.testing.assert_allclose(column("x"), x, atol=.5 + 1e-12, rtol=0)
            np.testing.assert_allclose(column("figure"), figure, atol=1e-15, rtol=0)
            np.testing.assert_allclose(figure, sim, atol=.5 * ymax / 4592 + 1e-12, rtol=0)
            if name.endswith("error"):
                np.testing.assert_allclose(column("baseline_x"), x, atol=.5 + 1e-12, rtol=0)
                np.testing.assert_allclose(column("baseline_y"), 280 + 9184 * GRID,
                                           atol=.5 + 1e-12, rtol=0)

    def test_fixed_points_and_yield(self):
        for kind, rounded, fidelity, order, coeff, cost in [
                ("T", .173, .910, 2, 5, 30), ("H", .141, .927, 3, 35, 15)]:
            a = analyze(weight_sums(self.channels[kind]))
            d = a["crossing_delta"]
            self.assertLess(d[0], 0)
            self.assertAlmostEqual(d[1], 0, delta=1e-12)
            self.assertGreater(d[2], 0)
            self.assertAlmostEqual(a["threshold"], rounded, delta=.0005)
            self.assertAlmostEqual(a["fidelity"], fidelity, delta=.0005)
            self.assertEqual(a["low_error_order"], order)
            for k, value in [("coefficient", coeff), ("limiting_yield", 1/cost),
                             ("exponent", math.log(order)/math.log(cost))]:
                self.assertAlmostEqual(a[k], value, delta=1e-12)
            for k in ("threshold", "polarization", "fidelity", "limiting_yield"):
                self.assertAlmostEqual(a[k], self.record[kind][k], delta=1e-12)
            out = a["rounds"]["0.15"][0]["error"]
            self.assertEqual(out < .15, kind == "T")
        self.assertAlmostEqual(self.record["T"]["threshold"], (1-math.sqrt(3/7))/2, delta=1e-12)

    def test_H_polarization(self):
        # Independently solve Eq. (36) after clearing its positive denominator.
        with localcontext() as ctx:
            ctx.prec = 55
            lo, hi = Decimal("0.1"), Decimal("0.2")
            for _ in range(170):
                e = (lo + hi) / 2
                z = 1 - 2*e
                if 1 - 15*z**7 + 15*z**8 - z**15 < 2*e*(1 + 15*z**8):
                    lo = e
                else:
                    hi = e
            self.assertAlmostEqual(self.record["H"]["threshold"], float(e), delta=1e-12)
            self.assertEqual(round(1 - 2*e, 3), Decimal("0.717"))
            self.assertEqual(1 - 2*round(e, 3), Decimal("0.718"))
