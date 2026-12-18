import sys
import math
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_shared_fit as z


class ZenSharedFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = z.run()

    def test_hull_intersection_and_slice(self):
        h = z.hull([(0, 0), (2, 0), (2, 2), (0, 2)])
        self.assertTrue(z.intersects(h, ((0.9, 1.1), (0.9, 1.1))))
        self.assertFalse(z.intersects(h, ((3, 4), (0, 1))))
        self.assertEqual(z.x_slice_bounds(h, (0.5, 1.5)), [0, 2])

    def test_required_circuits_are_kept_separate(self):
        result = self.result
        self.assertEqual(
            set(result["circuits"]) - set(result["joint_members"]),
            {"printed_8e", "9_0.stim", "9_5.stim"},
        )
        self.assertEqual(sum(r["circuit"] == "9_0.stim" for r in result["rows"]), 20)
        self.assertEqual(sum(r["circuit"] == "9_5.stim" for r in result["rows"]), 20)

    def test_common_weights_excluded_by_separation_bounds(self):
        circuits = self.result["circuits"]
        for name in ("printed_8e", "9_0.stim", "9_5.stim"):
            row = circuits[name]
            self.assertFalse(row["raw_box_intersects"])
            self.assertFalse(row["log_box_intersects"])
            raw = row["raw_bounds"]["error_at_target_acceptance_interval"]
            log = row["log_bounds"]["log_error_at_target_acceptance_interval"]
            self.assertTrue(raw[1] < 2.975 or raw[0] > 2.985)
            self.assertTrue(log[1] < math.log(2.975) or log[0] > math.log(2.985))

    def test_back_substitution(self):
        d = self.result
        self.assertEqual(sum(map(len, d["joint_members"].values())), 384)
        self.assertEqual(len(d["joint_members"]), 38)
        for scale in ("raw", "log"):
            self.assertEqual(len(d["joint_status"][scale]), 13)
            for name in d["joint_status"][scale]:
                w = d["circuits"][name][scale + "_witness"]
                rows = [r for r in d["rows"] if r["circuit"] == name]
                self.assertAlmostEqual(sum(w["weights"]), 1.0)
                self.assertGreaterEqual(min(w["weights"]), 0.0)
                a = c = 0.0
                for i, v in zip(w["indices"], w["weights"]):
                    r = rows[i]
                    a -= v * math.log(r["A"]) / r["p"]
                    t = r["Q"] / r["p"] ** 2
                    c += v * (math.log(t) if scale == "log" else t)
                if scale == "log":
                    c = math.exp(c)
                self.assertLess(abs(a - 8.22), 0.005)
                self.assertLess(abs(c - 2.98), 0.005)
                self.assertAlmostEqual(c, w["C"])


if __name__ == "__main__":
    unittest.main()
