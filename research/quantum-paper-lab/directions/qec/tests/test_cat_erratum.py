"""Check the revised law, occupation counting, conservative bound and original point set."""
import csv
import itertools
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import cat_capacity as prior
import cat_erratum as dss


class Erratum(unittest.TestCase):
    def test_revised_probabilities(self):
        for p in range(1, 15):
            for f in (.25, .75, .8098, .81112, 1):
                for (m, a), (n, b) in zip(dss.bell(p, f), prior.cat_flags(p, f), strict=True):
                    self.assertEqual(m, n)
                    for x, y in zip(a, b, strict=True):
                        self.assertAlmostEqual(x, y, places=14)
        for row in dss.normalization():
            self.assertAlmostEqual(row["v3"], 1, places=13)
            if row["p"] > 1:
                self.assertGreater(abs(row["both_old"]-1), .1)

    def test_orbits(self):
        for p, m in ((2, 3), (3, 5), (5, 3), (5, 5), (3, 8)):
            for f in (.25, .8098, .81112, 1):
                flags = list(dss.double(p, m, f))
                self.assertEqual(sum(w for w, _ in flags), 2**(p*m-1))
                self.assertAlmostEqual(math.fsum(w*sum(v) for w, v in flags), 1, places=13)
                self.assertAlmostEqual(dss.rate(p, m, f), prior.two_rate(p, m, f), places=13)

    def test_bound_from_marginals(self):
        # Directly marginalize the prior ordered outer-syndrome distribution.
        for f in (.8098, .810705, .811115):
            x, z = [], []
            for w, (a, b, c, d) in prior.two_flags(3, 5, f):
                total = a+b+c+d
                x.append(w*total*prior.entropy([(a+b)/total, (c+d)/total]))
            for flags in itertools.product(prior.cat_flags(3, f), repeat=5):
                weight = math.prod(n*sum(v) for n, v in flags)
                bias = math.prod((a+b-c-d)/(a+b+c+d) for _, (a, b, c, d) in flags)
                z.append(weight*prior.entropy([(1+bias)/2, (1-bias)/2]))
            row = dss.lower(f)
            self.assertAlmostEqual(row["h_x"], math.fsum(x), places=13)
            self.assertAlmostEqual(row["h_z"], math.fsum(z), places=13)
            self.assertGreater(row["lower_per_use"], 0)
            self.assertLess(row["lower_per_use"], row["joint_per_use"])
        self.assertLess(dss.lower(.8098)["hashing"], 0)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dss.run(folder/"metrics.json")
            data = json.loads((folder/"metrics.json").read_text())

            def rows(name):
                with (folder/(name+".csv")).open() as fp:
                    return list(csv.DictReader(fp))

            targets = rows("comparison")
            self.assertEqual([r["method"] for r in targets if r["passed"] == "False"], ["cat_3x5"])
            for r in targets:
                self.assertEqual(float(r["left"]) < 0 < float(r["right"]), r["passed"] == "True")
            self.assertEqual(len(targets), 19)
            self.assertFalse(data["paper_reproduced"])
            self.assertFalse(data["note36_order_matches"])
            pairs = rows("lengths")
            self.assertEqual({(int(r["inner"]), int(r["outer"])) for r in pairs},
                             {(p, m) for p in range(2, 26) for m in range(2, 26) if p*m <= 25})
            self.assertEqual(len(pairs), 38)
            self.assertFalse(any(r["in_note36_window"] == "True" for r in pairs))
            self.assertEqual(min(pairs, key=lambda r: float(r["root"]))["length"], "25")
            self.assertEqual(data["figure9_passed"], 43)
            chart = rows("figure8")
            self.assertEqual(len(chart), 1259)
            self.assertEqual(sum(r["cap_used"] == "True" for r in chart), 762)
            self.assertEqual([sum(float(r[k]) <= 2 for r in chart)
                              for k in ("continuous", "raw", "cap")], [1014, 1256, 1259])
            self.assertTrue(data["figure8_with_caps_matches"])
            for row in chart:
                for col, prefix in (("raw", ""), ("cap", "cap_")):
                    pts = [float(row[prefix+k]) for k in ("x", "y", "near_x", "near_y")]
                    self.assertAlmostEqual(math.dist(pts[:2], pts[2:]), float(row[col]), places=11)
