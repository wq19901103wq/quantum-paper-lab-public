"""Archive and decoder checks, including small analytically solvable examples."""
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import graphqec_color as c


class ColorTest(unittest.TestCase):
    def test_parity_and_error(self):
        for q in (.01, .15, .36):
            self.assertAlmostEqual(3*q*(1-q)**2+q**3, (1-(1-2*q)**3)/2)
            self.assertAlmostEqual(c.rate(3*q*(1-q)**2+q**3), q)
        q, n = .125, 80000
        slope = (c.rate(q+1e-6)-c.rate(q-1e-6))/2e-6
        self.assertAlmostEqual(c.estimate({"shots": n, "errors": n*q})[1],
                               slope*math.sqrt(q*(1-q)/(n-1)), places=11)
        with self.assertRaises(ValueError):
            c.rate(.5)

    def test_complete_grid(self):
        s = c.compare()["summary"]
        self.assertEqual(s["shots"], 5160000)
        self.assertEqual(s["within"], dict(GraphQEC=14, BPOSD=7, ConcatMatching=14))
        self.assertEqual(s["s1_within"], 28)
        self.assertLess(s["s1_max_pt"], .002)
        self.assertFalse(s["table1_pass"])
        self.assertTrue(s["table1_order_matches"])
        self.assertEqual(s["v2_vs_exact"]["points"], 12)
        self.assertEqual(s["v2_vs_exact"]["within"], 12)
        self.assertEqual(s["local_vs_exact"]["within"], 14)
        self.assertLess(s["basis_diagnostic"]["z"], -3)

    def test_wrong_release_or_sampling(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("s1.csv", "exact.json", "basis.json"):
                shutil.copy(c.DATA/name, folder)
            for field in ("shots", "checked", "p"):
                obj = json.loads((c.DATA/"counts.json").read_text())
                obj["rows"][0][field] += 1
                (folder/"counts.json").write_text(json.dumps(obj))
                with self.assertRaises(ValueError):
                    c.compare(folder)

    def test_xor(self):
        try:
            from graphqec_color_exact import distribution
        except ModuleNotFoundError as exc:
            if exc.name not in ("torch", "numpy"):
                raise
            self.skipTest("requires simulation environment")
        # The same flip twice cancels, while a second independent bit remains.
        p = distribution(2, [(1, .2), (1, .3), (2, .4)])
        self.assertAlmostEqual(sum(p), 1)
        self.assertAlmostEqual(p[3], (.2*.7+.8*.3)*.4)
        self.assertAlmostEqual(p[0], (.2*.3+.8*.7)*.6)


if __name__ == "__main__":
    unittest.main()
