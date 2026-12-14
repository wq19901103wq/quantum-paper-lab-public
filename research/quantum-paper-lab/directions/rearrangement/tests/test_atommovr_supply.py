import itertools, math, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atommovr_supply as s


class SupplyTests(unittest.TestCase):
    def test_enumeration(self):
        for p in (0, 0.1, 0.3, 0.5, 0.9, 1):
            probs = (1 - p, p / 2, p / 2)
            brute = math.fsum(
                math.prod(probs[k] for k in x)
                for x in itertools.product(range(3), repeat=6)
                if x.count(1) >= 2 and x.count(2) >= 2
            )
            self.assertAlmostEqual(s.joint(p, 6, 2), brute, places=13)
            self.assertAlmostEqual(s.direct(p, 6, 2), brute, places=13)

    def test_edges(self):
        self.assertEqual(s.joint(0), 0)
        self.assertEqual(s.joint(0.5, 3, 2), 0)
        self.assertAlmostEqual(s.joint(1, 2, 1), 0.5)
        self.assertEqual(s.interval(0), [0, 0])
        self.assertEqual(s.interval(1), [400, 400])
        self.assertIsNone(s.split(0, 0, 0, 0)["fresh_conditional"])
        with self.assertRaises(ValueError):
            s.split(2, 0, 1, 0)
        with self.assertRaises(ValueError):
            s.joint(-0.1)

    def test_archive(self):
        d = s.calculate()
        self.assertEqual(len(d["rows"]), 102)
        for r in d["rows"]:
            self.assertAlmostEqual(r["delta_pp"], r["shortage_pp"] + r["failure_pp"])
        r = next(
            r
            for r in d["rows"]
            if r["p"] == 0.3 and r["layout"] == "SEPARATE" and r["algorithm"] == "InsideOut"
        )
        self.assertEqual((r["shortage_pp"], r["failure_pp"], r["delta_pp"]), (-2.25, -0.25, -2.5))


if __name__ == "__main__":
    unittest.main()
