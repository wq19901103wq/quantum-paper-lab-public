"""Independent polynomial, mixture, and CLI checks for the triple envelope."""
import cmath
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import w_envelope as env
import w_orthogonal as orth


class EnvelopeTests(unittest.TestCase):
    def test_simplex_polynomial(self):
        # Entire rational simplex at resolution 24, including all faces.
        for a in range(25):
            for b in range(25-a):
                for c in range(25-a-b):
                    w = [a/24,b/24,c/24,(24-a-b-c)/24]
                    e2 = sum(w[i]*w[j] for i in range(4) for j in range(i))
                    e3 = sum(math.prod(x) for x in itertools.combinations(w,3))
                    self.assertGreaterEqual(e3+1e-14, max(0.,e2*(4*e2-1)/3))
                    self.assertGreaterEqual(e3+1e-14, env.triple(math.sqrt(e2))**3)
        self.assertAlmostEqual(env.triple(env.TMAX)**3, 1/16)

    def test_complex_mixtures(self):
        rng = random.Random(9152026)
        m = orth.wm.wo.output_matrix(12,0)
        vacuum = orth.wm.product([(1,0)]*4)
        checked = 0
        max_error = 0.
        for _ in range(200):
            states = []
            for _ in range(3):
                odds = [rng.uniform(.0001,.004) for _ in range(4)]
                # Include strongly asymmetric components and arbitrary phases.
                odds[rng.randrange(4)] = rng.uniform(.15,.3)
                states.append(orth.wm.product([
                    (1,cmath.rect(math.sqrt(x),rng.random()*2*math.pi)) for x in odds]))
            qs = [sum(abs(s[1<<j])**2 for j in range(4)) for s in states]
            lam = .1/sum(qs)
            if 3*lam > 1:
                continue
            components = [(lam,s) for s in states]+[(1-3*lam,vacuum)]
            obs = orth.direct(components,m)
            mean_t = 0.
            for s,qj in zip(states,qs):
                w = [abs(s[1<<j])**2/qj for j in range(4)]
                t = math.sqrt(sum(w[i]*w[j] for i in range(4) for j in range(i)))
                mean_t += lam*qj/.1*t
            self.assertLessEqual(env.cost(mean_t,obs["p"],.1),obs["r"]+1e-13)
            # Sector formula is independent of output phases.
            if obs["R"] <= 1:
                p,q,r = env.sector(obs["R"])
                max_error = max(max_error,abs(p-obs["p"]),abs(r-obs["r"]))
                self.assertGreaterEqual(obs["delta"]+1e-12,env.lower(obs["R"]))
                checked += 1
        self.assertGreater(checked,20)
        self.assertLess(max_error,1e-13)

    def test_root_and_convergence(self):
        for n in range(10):
            R = n/10
            p,q,r = env.sector(R)
            t = env.effective_t(R)
            self.assertGreaterEqual(env.cost(t,p,q)+1e-15,r)
            self.assertLessEqual(t,math.sqrt(3*R/8)+2*env.GUARD)
            self.assertLess(abs(env.lower(R,40)-env.lower(R,80)),1e-11)
        for invalid in (-1,float("nan"),float("inf"),1.1):
            with self.assertRaises(ValueError):
                env.effective_t(invalid)

    def test_cli_and_archives(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"metrics.json"
            cmd = [sys.executable,"-B",str(SCRIPTS/"w_envelope.py"),"--output",str(out)]
            subprocess.run(cmd,check=True,capture_output=True)
            first = out.read_bytes()
            csv = out.with_name("comparison.csv").read_bytes()
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(first,out.read_bytes())
            self.assertEqual(csv,out.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r",csv)
            data = json.loads(first)
            self.assertEqual(data["improved_points"],3)
            self.assertEqual(len(data["records"]),9)
            self.assertNotIn(str(Path(d)),first.decode())
            for row in data["records"]:
                self.assertLessEqual(row["lower"],row["upper"])
                self.assertEqual(row["status"],"unknown")


if __name__ == "__main__":
    unittest.main()
