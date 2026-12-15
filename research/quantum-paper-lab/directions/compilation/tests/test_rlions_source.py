import itertools
from pathlib import Path
import sys
import unittest
import zlib

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rlions_source as rs
from read_rlions_source import extract


class SourceTests(unittest.TestCase):
    def test_lattice(self):
        a = [1, 1.25, 2, 3.5, 3.5]
        ordered = sorted(sum(t)/len(a)/2 for t in itertools.product(a, repeat=len(a)))
        self.assertEqual(rs.empirical(a, 2), [ordered[78], ordered[-79]])
        self.assertEqual(rs.empirical([2]*100, 4), [.5, .5])
        with self.assertRaises(ValueError):
            rs.empirical([.13, .25], 1)

    def test_stream(self):
        rng = np.random.default_rng(4)
        data = [5., 0., .5]
        draws = [np.mean(rng.choice(sorted(data), 3)) for _ in range(1000)]
        np.testing.assert_allclose(rs.finite(data, np.random.default_rng(4)),
                                   np.percentile(draws, [2.5, 97.5]))

    def test_missing_vertices(self):
        pdf = b"\nstream\n"+zlib.compress(b"/A2 gs\n1 2 m\n")
        with self.assertRaises(ValueError):
            extract(pdf, "6")

    def test_all_bands(self):
        d, rows = rs.analyze()
        self.assertEqual(len(rows), 420)
        self.assertEqual(sum(s["common"] for s in d["figures"].values()), 167)
        self.assertEqual(sum(s["endpoints"] for s in d["figures"].values()), 168)
        row, = [r for r in rows if (r["figure"],r["method"],r["ions"],r["estimator"],r["point"])
                == ("6","x",42,"bootstrap","lower")]
        self.assertAlmostEqual(row["paper"], 3+7*(142.236409-37.205673)/(206.413835-37.205673), 8)
        self.assertTrue(row["passed"])
        self.assertEqual(d["figures"]["6"]["passed"]["bootstrap"], 48)
        self.assertFalse(d["paper_reproduced"])
