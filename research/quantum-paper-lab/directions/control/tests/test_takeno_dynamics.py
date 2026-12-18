import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import takeno_dynamics as d


class Dynamics(unittest.TestCase):
    def test_phase_average(self):
        for angle in (3.9, 1.5):
            t = math.radians(angle)
            q = d.gaussian_leakage(t)
            v = math.sqrt(q/(1-q))
            a = t*t
            original = math.exp(-a)*(v*math.cosh(a)+math.sinh(a)/v)
            self.assertAlmostEqual(original, 2*math.sqrt(q*(1-q)), places=14)
            self.assertAlmostEqual(v, math.sqrt(math.tanh(a)), places=14)

    def test_linewidth(self):
        p = d.passive(.0038)
        self.assertAlmostEqual(p["hwhm_Hz"] * 4*math.pi / p["gamma"], 1)
        r = math.sqrt((1-d.T)*(1-.0038))
        half = math.asin((1-r)/(2*math.sqrt(r)))/(math.pi*d.RT)
        self.assertAlmostEqual(p["discrete_hwhm_Hz"]/half, 1, places=12)
        self.assertAlmostEqual(p["discrete_power"], .5, places=12)

    def test_transfer(self):
        for x in (0, .5, .95, 1):
            loss = d.fit(x)
            b = 4*math.pi*d.F*d.RT/(d.T+loss)
            a = 4*x*d.DET*d.T/(d.T+loss)
            expected = [1-a/((1+x)**2+b*b), 1+a/((1-x)**2+b*b)]
            got = d.spectrum(x, 0, loss, noise=0, steps=1024)
            for y, ref in zip(got, expected):
                self.assertAlmostEqual(y, d.db(ref), delta=1e-6)

    def test_optima(self):
        for angle in (0, .1, 1.5, 3.9, 5):
            x = d.fixed(angle, .0038, d.OMEGA)
            y = d.spectrum(x, angle, .0038)[0]
            z = d.path(angle, d.OMEGA)
            v = d.spectrum(z, angle, d.fit(z))[0]
            for i in range(1001):
                self.assertLessEqual(y, d.spectrum(i/1000, angle, .0038)[0]+1e-10)
                self.assertLessEqual(v, d.spectrum(i/1000, angle, d.fit(i/1000))[0]+1e-10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/"run/metrics.json"
            subprocess.run([sys.executable, "-B", d.__file__, "--output", str(target)], check=True)
            m = json.loads(target.read_text())
            with target.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
        self.assertLess(m["rk4_max_db"], 1e-6)
        self.assertAlmostEqual((1-m["gain_x"])**-2, 18.7)
        g = m["groups"]
        self.assertEqual(g["printed/aoki_omega"]["passed"], 0)
        self.assertEqual(g["physical/aoki_omega"]["passed"], 1)
        self.assertAlmostEqual(g["gaussian/3.9"]["value"], -8.6803710872)
        self.assertAlmostEqual(g["gaussian/1.5"]["value"], -12.8129897043)
        self.assertEqual(len(rows), sum(v["n"] for v in g.values()))
        self.assertEqual(len({r["series"] for r in rows if r["series"].startswith("level_")}), 30)
        for model, n in [("gaussian", 588), ("physical", 588), ("printed", 78), ("printed_quiet", 59),
                         ("physical_quiet", 416)]:
            self.assertEqual(sum(g[model+"/"+s]["passed"] for s in
                                 ("1.5_s","1.5_a","3.9_s","3.9_a")), n)
        for key, n in [("physical/levels", 5367), ("physical/ridge", 126),
                       ("physical_path/ridge", 200), ("physical/star", 1), ("physical/zero", 1),
                       ("physical/100_a", 0), ("physical_gain/100_a", 1), ("physical_gain/100_s", 1),
                       ("ideal/3.9", 0), ("sideband/3.9", 0), ("small/3.9", 1), ("ideal/1.5", 1)]:
            self.assertEqual(g[key]["passed"], n, key)
        self.assertEqual(sum(v["passed"] for k,v in g.items() if k.startswith("offline/")), 6)
