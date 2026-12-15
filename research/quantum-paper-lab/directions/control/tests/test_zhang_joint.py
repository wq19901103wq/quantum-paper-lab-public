import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zhang_joint.py"
sys.path.insert(0, str(SCRIPT.parent))
import zhang_joint as j
from zhang_teleport import IDEAL, victor_variance


class JointTests(unittest.TestCase):
    def test_gain_and_both_inputs(self):
        # Ideal optics at arbitrary gain: vacuum contributes 1+2g²;
        # squeezed/anti excess terms both enter. Fidelity is only used at g=1.
        for gain in (.3,1.,1.7):
            expected = 1+2*gain*gain + (.4-1)*(gain+1)**2/2 + (4-1)*(gain-1)**2/2
            self.assertAlmostEqual(victor_variance(.4,4,IDEAL,gain),expected,places=13)
        self.assertAlmostEqual(j.propagate((1.,1.),.972,True), 1/(1/(.990**2*.988)+1),places=13)

    def test_physical_input(self):
        pair = (.4,4.)
        q = j.physical_lower(pair)
        s,a = (1+j.C*(v-1)/q for v in pair)
        self.assertAlmostEqual(s*a,1.,places=12)
        self.assertGreater(s,0.)
        s,a = j.input_pair(pair,.99)
        self.assertGreaterEqual(s*a,1.)

    def test_polynomial_intervals(self):
        self.assertEqual(j.polynomial_band(1,0,0,.25,.64,(0,1)),[(.5,.8)])
        self.assertEqual(j.polynomial_band(0,0,2,1,1.5,(0,1)),[])
        spans = j.polynomial_band(-1,1,0,.2,.24,(0,1))
        self.assertEqual(len(spans),2)
        self.assertTrue(all(.2-1e-12 <= -x*x+x <= .24+1e-12
                            for l,h in spans for x in (l,(l+h)/2,h)))

    def test_baselines_and_exclusions(self):
        metrics,rows = j.calculate()
        self.assertEqual(len(rows),62)
        self.assertEqual([s["passed"] for s in metrics["baseline"]],[1,7,7,2,1,1,1,7,4])
        self.assertTrue(all(not s["feasible"] for s in metrics["continuous"]))
        # Confirm each analytic constraint with direct Eq4 at a fixed dense validation set.
        data = j.load()
        for scan in metrics["continuous"]:
            for record in scan["constraints"]:
                name,power = record["series"],record["power_mw"]
                labels = ("observed_s","observed_a") if name=="square" else ("squeezed","anti")
                pair = tuple(next(j.linear(y) for x,y in data[10,label] if round(x)==round(power))
                             for label in labels) if round(power) else (1.,1.)
                for i in range(900,1001):
                    value = i/1000
                    xi = value if scan["parameter"]=="xi" else scan["fixed_xi"]
                    physical = j.physical_lower(pair) <= .988*xi*xi+1e-12
                    pred = j.propagate(pair,xi,scan["bob"],
                                       None if scan["parameter"]=="xi" else value)
                    direct = physical and abs(pred-record["paper"]) <= j.TOL
                    interval = any(l<=value<=h for l,h in record["allowed"])
                    self.assertEqual(direct,interval,(scan,record,value))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"metrics.json"
            subprocess.run([sys.executable,"-B",str(SCRIPT),"--output",str(output)],
                           check=True,capture_output=True,text=True)
            first = output.read_bytes()
            with output.with_name("comparison.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),62)
            subprocess.run([sys.executable,"-B",str(SCRIPT),"--output",str(output)],
                           check=True,capture_output=True,text=True)
            self.assertEqual(first,output.read_bytes())
            self.assertEqual(json.loads(first)["input_sha256"],j.DIGEST)


if __name__ == "__main__":
    unittest.main()
