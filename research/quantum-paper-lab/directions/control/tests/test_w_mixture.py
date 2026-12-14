"""Standard-library checks; stochastic checks supplement the analytic proof."""
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest
import json

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("wm",ROOT/"scripts/w_mixture.py")
wm=importlib.util.module_from_spec(spec)
spec.loader.exec_module(wm)


class MixtureTests(unittest.TestCase):
    def test_hadamard_and_nonuniform_constants(self):
        d,g=wm.constants(wm.wo.output_matrix(11,0))
        self.assertAlmostEqual(d,0)
        self.assertAlmostEqual(g,.5)
        for R in (0,.1,.3,.9,1,2):
            self.assertAlmostEqual(wm.norm_bound(wm.wo.output_matrix(11,0),R),
                                   max(0,.75*(1-R)-wm.GUARD))
        self.assertGreater(wm.constants(wm.wo.output_matrix(12,0))[0],0)

    def test_zero_q_and_zero_vacuum_components(self):
        vacuum=wm.product([(1,0)]*4)
        single=wm.product([(0,1)]+[(1,0)]*3)
        multi=wm.product([(0,1)]*4)
        for fig in (11,12):
            m=wm.wo.output_matrix(fig,0)
            a=wm.observe([(.8,vacuum),(.1,single),(.1,multi)],m)
            self.assertAlmostEqual(a["p"],.8)
            self.assertAlmostEqual(a["q"],.1)
            self.assertAlmostEqual(a["r"],.1)
            self.assertAlmostEqual(a["R"],64/3)
            self.assertAlmostEqual(sum(a["F"]),1)
            self.assertGreaterEqual(a["delta"],wm.norm_bound(m,a["R"]))
            a=wm.observe([(1.,single)],m)
            self.assertAlmostEqual(a["R"],0)
            self.assertGreaterEqual(a["delta"]+wm.GUARD,wm.norm_bound(m,0))
        with self.assertRaises(ValueError):
            wm.observe([(1.,vacuum)],m)

    def test_invalid(self):
        m=wm.wo.output_matrix(11,0)
        for R in (-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                wm.norm_bound(m,R)
        with self.assertRaises(ValueError):
            wm.constants([[1.]*4]*4)
        with self.assertRaises(ValueError):
            wm.product([(0,0)]*4)
        with self.assertRaises(ValueError):
            wm.simulate(999)

    def test_paper_grid(self):
        rows = wm.grid_checks()["rows"]
        self.assertEqual([r["R"] for r in rows], [i/10 for i in range(1, 10)])
        self.assertEqual(sum(r["count"] for r in rows), 1152)
        self.assertTrue(all(r["max_constraint_error"] < wm.GUARD for r in rows))

    def test_random_mixtures(self):
        r=wm.simulate(1000)
        self.assertLess(r["max_q_error"],1e-14)
        self.assertTrue(all(v>=-wm.GUARD for v in r["minimum_sample_slack"].values()))

    def test_archived_comparison_and_files(self):
        source=ROOT/"results/w-output-20261215/comparison.csv"
        if not source.exists():
            self.skipTest("archived digitization missing; integrator must run full comparison")
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/"metrics.json"
            result=wm.run(output)
            self.assertEqual(len(result["records"]),18)
            self.assertFalse(result["paper_reproduced"])
            self.assertEqual(json.loads(output.read_text())["excluded"],result["excluded"])
            for path in (output,output.with_name("comparison.csv")):
                self.assertNotIn(b"\r",path.read_bytes())
                self.assertNotIn(b"NaN",path.read_bytes())
            self.assertEqual(sum(r["strictly_excluded"] for r in result["records"] if r["figure"]==11),7)


if __name__=="__main__":
    unittest.main()
