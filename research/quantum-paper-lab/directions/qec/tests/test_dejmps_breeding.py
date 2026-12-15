"""Independent exact conjugacy, archive replay and stopping checks."""
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from dejmps_breeding import STARTS, entropy, fixed, optimal, relabel, run, step, werner


class BreedingTest(unittest.TestCase):
    def test_exact_conjugacy(self):
        # Includes non-Werner states and vanishing error components.
        for weights in ((51, 23, 17, 9), (60, 0, 10, 30), (1, 1, 1, 1)):
            p = tuple(Q(x, sum(weights)) for x in weights)
            nd, pd = step(relabel(p), "DE")
            nm, pm = step(p, "DM")
            self.assertEqual(nd, nm)
            self.assertEqual(pd, relabel(pm))
        # Werner input alone would hide a wrong permutation on the first round.
        self.assertNotEqual(step((Q(6,10), Q(1,10), Q(1,10), Q(2,10)), "DE")[0],
                            step((Q(6,10), Q(1,10), Q(1,10), Q(2,10)), "DM")[0])

    def test_closed_standard_and_erratum(self):
        for k in range(100, 201):
            f = k/200
            r = (1-f)/3
            accept, p = step(werner(f), "DR")
            expected = f*f+2*f*r+5*r*r
            self.assertAlmostEqual(accept, expected, places=14)
            self.assertAlmostEqual(p[0], (f*f+r*r)/expected, places=14)
            self.assertAlmostEqual(sum(p), 1, places=14)
            self.assertGreaterEqual(accept+1e-15, 5/9)
        self.assertEqual(entropy((1, 0, 0, 0)), 0)
        self.assertEqual(entropy((.25,)*4), 2)

    def test_stopping_against_long_enumeration(self):
        for f in STARTS[1:]:
            for method in ("DE", "DR", "DM"):
                p, remaining, candidates = werner(f), 1., []
                for _ in range(150):
                    # Independent entropy expression.
                    candidates.append(remaining*max(0, 1+sum(
                        x*math.log2(x) for x in p if x)))
                    accept, p = step(p, method)
                    remaining *= accept/2
                opt = optimal(f, method)
                best = max(candidates)
                self.assertAlmostEqual(opt["net"]/best, 1, places=11)
                self.assertEqual(opt["rounds"], candidates.index(best))
                self.assertLessEqual(opt["tail_bound"], opt["net"])
                self.assertLess(remaining, opt["net"])
        self.assertEqual(optimal(.5, "DE")["net"], 0)
        self.assertEqual(optimal(1, "DR")["rounds"], 0)
        with self.assertRaises(ArithmeticError):
            optimal(.501, "DR", budget=1)

    def test_outputs_and_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            metrics = run(Path(tmp))
            self.assertTrue(metrics["passed"])
            self.assertEqual(metrics["archive_points"], 11)
            self.assertEqual(len(metrics["rows"]), 15)
            self.assertEqual(json.loads((Path(tmp)/"metrics.json").read_text()), metrics)
            self.assertEqual(len((Path(tmp)/"comparison.csv").read_text().splitlines()), 16)
        self.assertAlmostEqual(fixed(1, "DE")["retained"], 1/1024)


if __name__ == "__main__":
    unittest.main()
