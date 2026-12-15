"""Offline tests; all temporary output stays under TMPDIR."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import w_orthogonal as w


class OrthogonalTests(unittest.TestCase):
    def setUp(self):
        self.m = w.wm.wo.output_matrix(12,0)

    def test_geometry(self):
        g = w.geometry(self.m)
        self.assertLess(g["identity_error"],1e-14)
        self.assertLess(g["basis_off_diagonal_error"],1e-14)
        # Independently bound B on a complete centered orthonormal basis.
        modes = [(1,1,-1,-1),(1,-1,1,-1),(1,-1,-1,1)]
        for mode in modes:
            norm = sum(sum(self.m[i][j]**2*mode[i]/2 for i in range(4))**2 for j in range(4))
            self.assertLessEqual(norm,.01+1e-14)

    def test_envelope_and_b_optimization(self):
        for b in (0.,.01,.1,.7,1.):
            values = [w.support(i/1000,b) for i in range(1001)]
            for i in range(1,1000):
                self.assertGreaterEqual(values[i+1]-values[i],-1e-14)
                self.assertLessEqual(values[i+1]-2*values[i]+values[i-1],1e-13)
        for n in range(101):
            t = n/100
            self.assertGreaterEqual(w.support(t,.1)+1e-14,
                                    max(w.support(t,k/1000) for k in range(101)))

    def test_endpoints_invalid_and_hadamard(self):
        self.assertAlmostEqual(w.lower(0),.7425-w.GUARD)
        self.assertEqual(w.lower(.99),0.)
        self.assertEqual(w.lower(2),0.)
        self.assertAlmostEqual(w.lower(.4,0),.45-w.GUARD)
        for R in (-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                w.lower(R)
        for s in (-.1,1.1,float("nan")):
            with self.assertRaises(ValueError):
                w.lower(.1,s)
        with self.assertRaises(ValueError):
            w.geometry([[1.]*4]*4)

    def test_explicit_counterexample_to_equal_amplitude_bound(self):
        # Fully separable vacuum + singleton, exactly q=.1 and R=0.
        vacuum = w.wm.product([(1,0)]*4)
        singleton = w.wm.product([(0,1)]+[(1,0)]*3)
        obs = w.direct([(.9,vacuum),(.1,singleton)],self.m)
        self.assertAlmostEqual(obs["q"],.1)
        self.assertEqual(obs["R"],0.)
        self.assertAlmostEqual(obs["delta"],.744975)
        self.assertLess(obs["delta"],.75-1e-4)
        self.assertGreaterEqual(obs["delta"],w.lower(0))

    def test_complex_direct_observation(self):
        state = w.wm.product([(1,1j),(2,-1j),(1,2),(3,1j)])
        obs = w.direct([(1.,state)],self.m)
        reference = w.wm.observe([(1.,state)],self.m)
        for key in ("p","q","r","R","delta"):
            self.assertAlmostEqual(obs[key],reference[key])
        self.assertAlmostEqual(sum(obs["F"]),1.)
        self.assertGreaterEqual(obs["delta"]+1e-12,w.lower(obs["R"]))

    def test_all_nine_fixed_constraints(self):
        diag = w.diagnostics(self.m)
        self.assertEqual(diag["mixtures"],72)
        self.assertEqual([r["R"] for r in diag["rows"]],[n/10 for n in range(1,10)])
        for row in diag["rows"]:
            self.assertLess(row["max_constraint_error"],1e-10)
            self.assertGreaterEqual(row["minimum_slack"],-1e-10)

    def test_cli_and_repeatability(self):
        with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as tmp:
            target = Path(tmp)/"arbitrary"/"output"
            subprocess.run([sys.executable,"-B",w.__file__,"--outdir",str(target)],
                           check=True,capture_output=True,text=True)
            first = {p.name:p.read_bytes() for p in target.iterdir()}
            result = w.run(target)
            self.assertEqual(first,{p.name:p.read_bytes() for p in target.iterdir()})
            self.assertEqual(len(result["records"]),9)
            self.assertEqual(result["excluded"],0)
            self.assertFalse(result["minimum_determined"])
            with (target/"comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),9)
            self.assertEqual(json.loads((target/"metrics.json").read_text()),result)
            self.assertTrue(all(r["gain"]>0 for r in result["records"]))
            self.assertGreater(result["records"][-1]["difference"],0)
            self.assertLess(result["records"][-1]["band_gap"],0)


if __name__ == "__main__":
    unittest.main()
