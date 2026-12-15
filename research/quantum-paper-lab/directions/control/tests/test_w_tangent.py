"""Independent diagnostics of scalar global supports; samples are not proofs."""
import ast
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
import w_tangent as wt


class TangentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = wt.env.orth.wm.wo.output_matrix(12, 0)

    def objective(self, axis, c, k):
        x = list(c)
        x.insert(axis, 1.)
        S = sum(z*z for z in x)
        F = [sum(row[j]*x[j] for j in range(4))**2/S for row in self.m]
        t = math.sqrt(sum(x[i]**2*x[j]**2 for i, j in wt.PAIRS))/S
        return math.sqrt(sum((f-.25)**2 for f in F))-k*t

    def test_polynomial_and_boxes(self):
        rng = random.Random(20261215)
        for axis in range(4):
            poly = wt.polynomial(self.m, axis)
            cover = wt.Cover(self.m, 1.275)
            for _ in range(35):
                r = [rng.uniform(.001, .25) for _ in range(3)]
                c = [rng.uniform(-1+r[j], 1-r[j]) for j in range(3)]
                x = list(c)
                x.insert(axis, 1.)
                S = sum(z*z for z in x)
                direct = sum((sum(row[j]*x[j] for j in range(4))**2-S/4)**2 for row in self.m)
                self.assertAlmostEqual(direct, wt.value(poly, c), places=12)
                cap, center = cover.bound(axis, c, r)
                self.assertAlmostEqual(center, self.objective(axis, c, 1.275), places=12)
                for signs in itertools.product((-1, 0, 1), repeat=3):
                    point = [c[j]+signs[j]*r[j] for j in range(3)]
                    self.assertLessEqual(self.objective(axis, point, 1.275), cap+1e-12)
            # Singular t=0, and exactly uniform output H=0.
            for c in ((0., 0., 0.), (1., 0., 0.), (1., 1., 1.)):
                cap, _ = cover.bound(axis, c, (.01,)*3)
                self.assertLessEqual(self.objective(axis, c, 1.275), cap)

    def test_complex_split(self):
        rng = random.Random(179)
        for _ in range(200):
            z = [complex(rng.uniform(-1, 1), rng.uniform(-1, 1)) for _ in range(4)]
            norm = sum(abs(x)**2 for x in z)
            z = [x/math.sqrt(norm) for x in z]
            w = [abs(x)**2 for x in z]
            total = math.sqrt(sum(w[i]*w[j] for i, j in wt.PAIRS))
            mixed_t, F = 0., [0.]*4
            for part in ([x.real for x in z], [x.imag for x in z]):
                weight = sum(x*x for x in part)
                a = [x/math.sqrt(weight) for x in part]
                mixed_t += weight*math.sqrt(sum(a[i]**2*a[j]**2 for i, j in wt.PAIRS))
                for i, row in enumerate(self.m):
                    F[i] += weight*sum(row[j]*a[j] for j in range(4))**2
            self.assertLessEqual(mixed_t, total+1e-14)
            direct = [abs(sum(row[j]*z[j] for j in range(4)))**2 for row in self.m]
            self.assertLess(max(abs(a-b) for a, b in zip(F, direct)), 1e-14)

    def test_budget_and_validation(self):
        ast.parse((SCRIPTS/"w_tangent.py").read_text(), feature_version=(3, 11))
        self.assertEqual(wt.classify(.52, .6, .5), "unknown")
        self.assertEqual(wt.classify(.520001, .6, .5), "excluded")
        self.assertEqual(wt.classify(.49, .51, .5), "compatible")
        cover = wt.Cover(self.m, 1.275)
        result = cover.certify(budget=0)
        self.assertTrue(result["budget_exhausted"])
        self.assertEqual(result["leaves"], 4)
        self.assertGreaterEqual(result["b"], result["sampled_max"])
        for k in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                wt.Cover(self.m, k)
        with self.assertRaises(ValueError):
            cover.certify(budget=-1)
        broken = [row[:] for row in self.m]
        broken[0][0] += .01
        with self.assertRaises(ValueError):
            wt.Cover(broken, 1.)

    def test_cli_and_full_mixtures(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"metrics.json"
            cmd = [sys.executable, "-B", str(SCRIPTS/"w_tangent.py"), "--output", str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            result = json.loads(out.read_text())
            first_csv = out.with_name("comparison.csv").read_bytes()
            subprocess.run(cmd, check=True, capture_output=True)
            repeat = json.loads(out.read_text())
            self.assertEqual(first_csv, out.with_name("comparison.csv").read_bytes())
            self.assertEqual(result, repeat)
            self.assertNotIn(b"\r", first_csv)
            self.assertEqual(len(result["records"]), 9)
            self.assertEqual([r["R"] for r in result["records"] if r["status"] == "excluded"], [.6, .7, .8, .9])
            self.assertTrue(all(r["gain"] > 0 for r in result["records"]))
            self.assertTrue(all(s["gap"] < .000201 for s in result["supports"]))
            # Independent full 16-amplitude product mixtures, arbitrary phases.
            rng = random.Random(1987)
            orth = wt.env.orth
            vacuum = orth.wm.product([(1, 0)]*4)
            checked = 0
            for _ in range(150):
                states = []
                for component in range(3):
                    odds = [rng.uniform(.0001, .004) for _ in range(4)]
                    odds[rng.randrange(4)] = rng.uniform(.15, .3)
                    phases = [rng.uniform(-math.pi, math.pi) for _ in range(4)]
                    states.append(orth.wm.product([(1, math.sqrt(x)*
                        complex(math.cos(phi), math.sin(phi))) for x, phi in zip(odds, phases)]))
                qs = [sum(abs(s[1<<j])**2 for j in range(4)) for s in states]
                lam = .1/sum(qs)
                if 3*lam > 1:
                    continue
                obs = orth.direct([(lam, s) for s in states]+[(1-3*lam, vacuum)], self.m)
                if not 0 <= obs["R"] <= 1:
                    continue
                T = wt.env.effective_t(obs["R"])
                cap = min(s["b"]+s["k"]*T for s in result["supports"])
                bound = max(0., .75-cap*cap-wt.GUARD)
                self.assertGreaterEqual(obs["delta"]+1e-12, bound)
                checked += 1
            self.assertGreater(checked, 20)


if __name__ == "__main__":
    unittest.main()
