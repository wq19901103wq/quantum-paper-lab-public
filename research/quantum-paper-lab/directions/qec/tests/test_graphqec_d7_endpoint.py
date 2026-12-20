"""Offline checks for the TCd7 inference and reference grid."""
import csv
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import graphqec_d7_endpoint as d7
import graphqec_d7_s1 as s1

FOLDER = ROOT/"results/graphqec-d7-endpoint-20261220"


class Endpoint(unittest.TestCase):
    def test_disjoint_coverage(self):
        blocks = [dict(index=i, errors=i) for i in range(80)]
        record = d7.combine([({}, blocks[::2]), ({}, blocks[1::2])])
        self.assertEqual(record["blocks"], blocks)
        for parts in ([({}, blocks[:-1])], [({}, blocks[:-1]+blocks[:1])],
                      [({}, blocks[:40]), ({"p": .005}, blocks[40:])]):
            with self.assertRaises(ValueError):
                d7.combine(parts)

    def test_grid(self):
        with (FOLDER/"reference.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([float(r["p"]) for r in rows], list(s1.GRID))
        for row in rows:
            q = int(row["initial_errors"])/int(row["initial_shots"])
            p = (1 - (1-2*q)**(1/7))/2
            diff = abs(math.log10(float(row["figure"])/p))*float(row["y_pt_per_decade"])
            self.assertLess(diff, .002)
        self.assertEqual(sum(int(r["initial_shots"]) for r in rows), 35600000)
        self.assertEqual([int(rows[-1][k]) for k in ("initial_errors", "initial_shots",
                          "updated_errors", "updated_shots")], [15641, 80000, 106700, 547000])

    def test_replay(self):
        _, (original, endpoint) = s1.replay(FOLDER)
        self.assertEqual((original["errors"], original["shots"]), (7327, 120000))
        self.assertEqual((endpoint["p"], endpoint["shots"]), (.0075, 80000))
        blocks = json.loads((FOLDER/"blocks.json").read_text())
        self.assertEqual(blocks["meta"]["parameters"], 11085429)
        self.assertEqual(blocks["meta"]["checkpoint"],
                         "af5175f6b122f3df7edfff69ec1cf808c774698b87b3f90fcf9ffdbb633e3297")
        q = sum(r["errors"] for r in blocks["blocks"])/80000
        self.assertAlmostEqual(.5*(1-(1-2*endpoint["rate"])**7), q)
        self.assertAlmostEqual(endpoint["initial_reference"], .03420105644746302)
        self.assertAlmostEqual(endpoint["updated_reference"], .03410309987139798)
        for label, p, n in (("initial", 15641/80000, 80000), ("updated", 106700/547000, 547000)):
            def se(x, count):
                return math.sqrt(x*(1-x)/(count-1)) / (7 * (1-2*x)**(6/7))
            limit = 3*math.hypot(se(q, 80000), se(p, n))
            self.assertAlmostEqual(endpoint[label+"_limit"], limit)
            self.assertEqual(endpoint[label+"_within"], abs(endpoint[label+"_delta"]) < limit)
