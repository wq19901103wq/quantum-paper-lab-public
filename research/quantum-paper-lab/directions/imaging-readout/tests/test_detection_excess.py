"""Independent checks and archive regressions for detection_excess.py."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import detection_excess as de


def group(h, empty, occupied):
    pts = {}
    for ms, val in zip(de.TIMES_MS, empty):
        pts["empty", ms] = {"delta": val, "tolerance": h}
    for ms, val in zip(de.TIMES_MS, occupied):
        pts["occupied", ms] = {"delta": val, "tolerance": h}
    return {
        "figure": 10,
        "tolerance": h,
        "points": pts,
        "within": {"empty": 0, "occupied": 0},
    }


class IndependentTests(unittest.TestCase):
    def test_constant_case(self):
        g = group(1.0, [0.0] * 12, [2.0] * 12)
        rec = de.solve_joint(g)
        self.assertAlmostEqual(rec["a"]["m"], 1.0)
        self.assertAlmostEqual(rec["a"]["a"], 1.0)
        for model in ("a+bt", "a+bt+ct2"):
            self.assertLess(rec[model]["m"], 1.0)
            self.assertTrue(rec[model]["ok"])
        empty = de.solve_empty(g)
        self.assertAlmostEqual(empty["m"], 0.0)

    def test_seconds_units(self):
        t = [ms / 1000.0 for ms in de.TIMES_MS]
        ab = de.solve_joint(group(1.0, [0.0] * 12, [0.8 * x for x in t]))["a+bt"]
        self.assertLess(ab["m"], 1e-9)
        self.assertAlmostEqual(ab["a"], 0.0, places=6)
        self.assertAlmostEqual(ab["b"], 0.8, places=6)
        abc = de.solve_joint(
            group(1.0, [0.0] * 12, [-0.3 * x + 0.2 * x * x for x in t])
        )["a+bt+ct2"]
        self.assertLess(abc["m"], 1e-9)
        self.assertAlmostEqual(abc["b"], -0.3, places=6)
        self.assertAlmostEqual(abc["c"], 0.2, places=6)

    def test_origin_minimax_known(self):
        lin = de.origin_minimax([1.0, 3.0], None, [1.0, 1.0])
        self.assertAlmostEqual(lin["m"], 0.5)
        self.assertAlmostEqual(lin["b"], 500.0)
        q = [5.0, 10.0, 20.0, 40.0]
        s = [x * x for x in q]
        quad = de.origin_minimax(q, s, [0.1 * a - 0.002 * b for a, b in zip(q, s)])
        self.assertLess(quad["m"], 1e-9)
        self.assertAlmostEqual(quad["b"], 100.0, places=6)
        self.assertAlmostEqual(quad["c"], -2000.0, places=6)

    def test_ab_interval_matches(self):
        data, _, _ = de.load_input(de.INPUT)
        g = data["gn81"]
        m = de.solve_joint(g)["a+bt"]["m"]

        def feasible(M):
            h = g["tolerance"]
            ys, qs = [], []
            for kind in de.KINDS:
                for ms in de.TIMES_MS:
                    ys.append(g["points"][kind, ms]["delta"] / h)
                    qs.append(ms / h if kind == "occupied" else 0.0)
            lo, hi = -float("inf"), float("inf")
            for i in range(len(ys)):
                for j in range(i + 1, len(ys)):
                    dq, dy = qs[i] - qs[j], ys[i] - ys[j]
                    if abs(dq) < 1e-14:
                        if abs(dy) > 2 * M + 1e-12:
                            return False
                    else:
                        a, b = sorted(((dy - 2 * M) / dq, (dy + 2 * M) / dq))
                        lo, hi = max(lo, a), min(hi, b)
            return lo <= hi

        self.assertFalse(feasible(m - 1e-5))
        self.assertTrue(feasible(m + 1e-5))


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.rows, cls.sha = de.load_input(de.INPUT)
        cls.methods, cls.summary = de.build(cls.data)

    def test_shape_summary(self):
        self.assertEqual(self.rows, 168)
        self.assertEqual(len(self.methods), 7)
        self.assertEqual(
            self.summary["within_models"], {"a": 0, "a+bt": 0, "a+bt+ct2": 0}
        )
        self.assertEqual(self.summary["empty_ok"], 1)
        self.assertEqual(self.summary["empty_fail_diff_bt2_ok"], [])

    def test_gn_values(self):
        gn81 = self.methods["gn81"]
        self.assertTrue(gn81["empty"]["ok"])
        self.assertAlmostEqual(gn81["empty"]["m"], 0.84131883)
        self.assertEqual(gn81["ew"], 11)
        self.assertEqual(
            gn81["models"]["a+bt+ct2"]["lim"],
            ["occupied@20", "occupied@50", "occupied@35", "occupied@70"],
        )
        self.assertAlmostEqual(gn81["models"]["a+bt+ct2"]["m"], 2.2128565)
        self.assertAlmostEqual(gn81["diff"]["bt2"]["m"], 1.4048918)
        paper = self.methods["gn_paper"]
        self.assertFalse(paper["empty"]["ok"])
        self.assertAlmostEqual(paper["empty"]["m"], 8.4840869)
        self.assertAlmostEqual(paper["models"]["a+bt+ct2"]["m"], 8.4840869)
        self.assertAlmostEqual(paper["diff"]["bt2"]["m"], 1.2511305)

    def test_witnesses_match_multiplier(self):
        for name, rec in self.methods.items():
            h = rec["h"]
            for mrec in rec["models"].values():
                worst = 0.0
                for kind in de.KINDS:
                    for ms in de.TIMES_MS:
                        t = ms / 1000.0
                        pred = mrec["a"]
                        if kind == "occupied":
                            pred += mrec.get("b", 0.0) * t + mrec.get("c", 0.0) * t * t
                        delta = self.data[name]["points"][kind, ms]["delta"]
                        worst = max(worst, abs(delta - pred) / h)
                self.assertAlmostEqual(worst, mrec["m"], places=5)
                self.assertEqual(mrec["ok"], mrec["m"] <= 1.0 + 1e-12)


if __name__ == "__main__":
    unittest.main()
