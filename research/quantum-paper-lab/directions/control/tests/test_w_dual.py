"""Constraint and amplitude tests for the new Fig12 constructions."""
import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPTS))
import w_dual as dual


class DualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=dual.orth.wm.wo.output_matrix(12,0)

    def test_target_small_root(self):
        for R in (.1,.5,.9):
            r=dual.target_r(R)
            self.assertAlmostEqual(8*(.9-r)*r/.03,R,places=13)
        for R in (0,1,float("nan")):
            with self.assertRaises(ValueError):
                dual.target_r(R)

    def test_two_nonvacuum_components_and_complex_phases(self):
        phases=[0.1,.3,-.4,.7]
        x=[math.log(v) for v in [.2,.0001,.0001,.0001]+[.03]*4]+phases*2
        c=dual.evaluate(x,self.m,.5)
        self.assertIsNotNone(c)
        self.assertGreater(min(c["weights"]),0)
        obs=dual.amplitude_check(c,self.m)
        self.assertAlmostEqual(obs["q"],.1,places=13)
        self.assertAlmostEqual(obs["R"],.5,places=12)
        self.assertLess(obs["formula_difference"],1e-13)
        self.assertLess(obs["observer_difference"],1e-13)
        self.assertLess(obs["normalization_error"],1e-13)

    def test_reject_infeasible(self):
        x=[math.log(.00001)]*8+[0.]*8
        self.assertIsNone(dual.evaluate(x,self.m,.9))
        with self.assertRaises(ValueError):
            dual.evaluate([0.],self.m,.5)

    def test_full_cli_and_all_witnesses(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/"metrics.json"
            subprocess.run([sys.executable,"-B",str(SCRIPTS/"w_dual.py"),
                            "--output",str(output)],check=True,stdout=subprocess.DEVNULL)
            result=json.loads(output.read_text())
            with output.with_name("comparison.csv").open() as stream:
                rows=list(csv.DictReader(stream))
            self.assertEqual(len(rows),9)
            self.assertEqual([r["R"] for r in result["records"]],[k/10 for k in range(1,10)])
            for row,witness in zip(result["records"],result["witnesses"]):
                self.assertLessEqual(row["lower"],row["upper"])
                self.assertLessEqual(row["upper"],row["previous_upper"])
                self.assertEqual(row["status"],dual.wd.classify(row["lower"],row["upper"],row["paper"]))
                for c in witness["constructions"]:
                    if c["status"]=="infeasible_start":
                        continue
                    obs=c["amplitude_check"]
                    self.assertGreaterEqual(min(c["weights"]),0)
                    self.assertAlmostEqual(sum(c["weights"]),1,places=13)
                    self.assertLess(abs(obs["R"]-row["R"]),1e-10)
                    self.assertLess(abs(obs["q"]-.1),1e-12)
                    self.assertLess(obs["formula_difference"],1e-12)
                    self.assertLess(obs["observer_difference"],1e-12)
                for c in witness["pure_edge_constructions"]:
                    obs=c["amplitude_check"]
                    self.assertLess(abs(obs["R"]-row["R"]),1e-10)
                    self.assertLess(abs(obs["q"]-.1),1e-12)
                    self.assertLess(obs["polynomial_error"],1e-12)
                    self.assertLess(obs["observer_difference"],1e-12)
            # Upper in tolerance alone is insufficient.
            first=result["records"][0]
            self.assertLess(abs(first["upper"]-first["paper"]),.02)
            self.assertEqual(first["status"],"unknown")


if __name__=="__main__":
    unittest.main()
