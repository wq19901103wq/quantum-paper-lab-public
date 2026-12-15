import csv
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPTS))
import w_direction as wd


class DirectionTests(unittest.TestCase):
    def setUp(self):
        self.m=wd.orth.wm.wo.output_matrix(12,0)

    def test_cover_and_support(self):
        rng=random.Random(73)
        for _ in range(100):
            face=rng.randrange(6)
            x,y=[rng.uniform(-1,1) for _ in range(2)]
            u=wd.direction(face,x,y)
            self.assertAlmostEqual(sum(u),0.)
            self.assertAlmostEqual(sum(v*v for v in u),1.)
            self.assertLessEqual(wd.joint_support(self.m,.2,u),
                                 wd.orth.support(math.sqrt(.075),.1)+1e-12)
        # A complete root cover remains safe even with zero splits.
        b=wd.global_bound(self.m,.2,budget=0)
        for _ in range(100):
            u=wd.direction(rng.randrange(6),rng.uniform(-1,1),rng.uniform(-1,1))
            self.assertLessEqual(wd.joint_support(self.m,.2,u),b["support_upper"])

    def test_witness_independent(self):
        for R in (.1,.5,.9):
            obs=wd.feasible(self.m,R)
            psi=wd.orth.wm.product([(1,math.copysign(math.sqrt(t),self.m[obs["phase_row"]][j]))
                                   for j,t in enumerate(obs["odds"])])
            vacuum=wd.orth.wm.product([(1,0)]*4)
            actual=wd.orth.wm.observe([(obs["weight"],psi),(1-obs["weight"],vacuum)],self.m)
            for key in ("q","R","delta"):
                self.assertAlmostEqual(actual[key],obs[key],places=10)
            self.assertGreaterEqual(obs["weight"],0.)
            self.assertLessEqual(obs["weight"],1.+wd.GUARD)
            self.assertGreaterEqual(actual["delta"],wd.orth.lower(R)-wd.GUARD)

    def test_classification(self):
        self.assertEqual(wd.classify(.49,.51,.5),"compatible")
        self.assertEqual(wd.classify(.53,.6,.5),"excluded")
        self.assertEqual(wd.classify(.1,.47,.5),"excluded")
        self.assertEqual(wd.classify(.1,.51,.5),"unknown")
        self.assertEqual(wd.classify(.52,.6,.5),"unknown")

    def test_cli_nine_points_and_determinism(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/"metrics.json"
            cmd=[sys.executable,"-B",str(SCRIPTS/"w_direction.py"),"--output",str(output)]
            subprocess.run(cmd,check=True,capture_output=True)
            first=output.read_bytes()
            data=json.loads(first)
            self.assertEqual([r["R"] for r in data["records"]],[n/10 for n in range(1,10)])
            for r in data["records"]:
                self.assertGreaterEqual(r["lower"],r["orthogonal_lower"])
                self.assertLessEqual(r["lower"],r["upper"])
            with output.with_name("comparison.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),9)
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(first,output.read_bytes())


if __name__=="__main__":
    unittest.main()
