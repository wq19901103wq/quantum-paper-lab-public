import json
from pathlib import Path
import sys
import unittest
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
import dejmps_basin as basin


class BasinTest(unittest.TestCase):
    def test_threshold_identity_exact(self):
        for q in [(50,48,0,2), (51,49,0,0), (55,5,16,24)]:
            weights = tuple(Fraction(x,100) for x in q)
            nxt, prob = basin.step(*weights)
            self.assertEqual(2*nxt[0]-1, basin.auxiliary(*weights)/prob)
            self.assertEqual(sum(nxt), 1)

    def test_non_strict_step(self):
        weights = (Fraction(3,5), Fraction(2,5), 0, 0)
        nxt, _ = basin.step(*weights)
        self.assertEqual(nxt[0], Fraction(13,25))
        self.assertEqual(basin.auxiliary(*nxt), basin.auxiliary(*weights))

    def test_slow_and_ideal_inputs(self):
        self.assertEqual(basin.decimal_hit((51,32,3,14)), 19)
        self.assertEqual(basin.analyze((1.,0.,0.,0.)), (0, False, False, False))
        self.assertTrue(basin.analyze((.49,0.,0.,.51))[-1])

    def test_all_inputs(self):
        m = basin.run()
        record = json.loads((ROOT/"results/dejmps-basin-20261214/metrics.json").read_text())
        self.assertEqual(m["first_step"]["count"], 23426)
        self.assertEqual(m["main_size"], 22100)
        self.assertEqual(m["boundary"]["count"], 1326)
        self.assertEqual(m["missing"]+m["escaped"]+m["decimal_mismatches"]+m["auxiliary_decreased"], 0)
        self.assertEqual(list(map(list, m["slowest_inputs_percent"])), record["slowest_inputs_percent"])
        self.assertEqual(m["decreased"], 8006)
        self.assertEqual(m["boundary"]["stable_max_drift"], 0)
        for field in ["normalization_error", "population_max_error", "acceptance_max_error"]:
            self.assertLessEqual({**m["first_step"], **m["boundary"]}[field], basin.TOL)
