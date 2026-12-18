from fractions import Fraction as F
from pathlib import Path
import sys, unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_joint_bound as m


class JointBound(unittest.TestCase):
    def test_exact_map(self):
        for p in (F(0), F(2, 10**12), F(1, 100), F(1, 2)):
            z = 1 - 2 * p
            d = 1 + 2 * z**6 + z**8
            self.assertEqual(m.model.step("A", p), (F(1, 2) - 2 * z**5 / d, d / 4))
        self.assertGreater(m.model.step("A", F(2, 10**12))[0], F(36, 10**24))

    def test_all_four_cells(self):
        data = m.read()
        rows = m.evaluate(data)
        self.assertEqual(len(rows), 32)
        for r in rows:
            cm, em = r["cost_display"], r["error_display"]
            parent, child = r["parent"], r["child"]
            bad_cost = cm == "truncate" and child in {"AAA", "BAAA"}
            bad_error = em == "truncate" and child == "BBA"
            self.assertEqual(not r["cost_only_possible"], bad_cost)
            self.assertEqual(not r["error_only_possible"], bad_error)
            self.assertEqual(not r["both_possible"], bad_cost or bad_error)
            if r["both_possible"]:
                start = F(r["parent_error"]), F(r["parent_cost"])
                end = m.model.advance(child[-1], start)
                for key, (x, c) in [(parent, start), (child, end)]:
                    (a, b), (l, u) = m.windows(data[key], cm, em)
                    self.assertTrue(l <= x < u and a <= c < b)

    def test_common_rectangle(self):
        data = m.read()
        self.assertEqual(len(m.rectangle(data)), 4)
        for x in ("0.000909", "0.000910"):
            for c in ("5.5220", "5.5222"):
                state = F(x), F(c)
                for i in range(4):
                    a, b = state
                    for em in m.MODES:
                        (l, u), (s, t) = m.windows(data["A" * (i + 1)], "nearest", em)
                        self.assertTrue(l < b < u and s < a < t)
                    if i < 3:
                        state = m.model.advance("A", state)
