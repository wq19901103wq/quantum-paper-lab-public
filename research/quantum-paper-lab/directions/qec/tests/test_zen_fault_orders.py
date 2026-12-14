"""Tests for scripts/zen_fault_orders.py (Python-3.9 standard library only)."""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_fault_orders as zf

ROOT = Path(__file__).resolve().parents[1]
SAVED = ROOT / "results" / "zen-surface17-20261211" / "metrics.json"
# Known minimum-weight X recovery on the four published Z checks.
LUT = [0, 1, 1, 1, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0]


class ZenFaultOrdersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads(SAVED.read_text())
        ref = json.loads(zf.FIG.read_text())
        words = json.loads(zf.TABLE.read_text())["code_generators"]["Surface-17"]
        cls.zs = [w for w in words if "Z" in w]
        cls.decomp = {}
        for mode in ("flag", "msmt"):
            gates = zf.build_circuit(ref[mode])
            cls.decomp[mode] = zf.decompose(gates, mode, cls.zs)

    def test_decoder_lut_and_single_data_x(self):
        self.assertEqual(zf.decoder_lut(self.zs), LUT)
        masks = [sum(1 << q for q, c in enumerate(w) if c == "Z") for w in self.zs]
        for q in range(9):
            bits = 1 << q
            s = sum(((zf.popcount(bits & masks[j]) & 1) << j) for j in range(4))
            self.assertEqual(LUT[s], 1)  # the weight-one recovery undoes the flip

    def test_matches_saved_exact_solution(self):
        for mode in ("flag", "msmt"):
            N = len(self.decomp[mode]["total_k"]) - 1
            for row in self.saved[mode]["points"]:
                with self.subTest(mode=mode, p=row["p"]):
                    pa = zf.point_analysis(row["p"], N, self.decomp[mode])
                    rel = max(abs(pa["exact"] - row["exact"]) / row["exact"],
                              abs(pa["acceptance"] - row["acceptance"])
                              / row["acceptance"])
                    self.assertLess(rel, 1e-9)
                    lo, hi, _ = zf.tolerance_band(pa["exact"], pa["acceptance"])
                    self.assertEqual(lo <= row["paper"] <= hi, row["within_tolerance"])

    def test_matches_saved_probes_order_and_ratio(self):
        for mode in ("flag", "msmt"):
            N = len(self.decomp[mode]["total_k"]) - 1
            q1 = zf.point_analysis(1e-6, N, self.decomp[mode])["exact"]
            q2 = zf.point_analysis(1e-5, N, self.decomp[mode])["exact"]
            self.assertAlmostEqual(q1, self.saved[mode]["low_p"][0]["exact"], delta=1e-20)
            self.assertAlmostEqual(q2, self.saved[mode]["low_p"][1]["exact"], delta=1e-18)
            self.assertAlmostEqual(math.log10(q2 / q1), self.saved[mode]["order"], places=9)
        ratio = self.saved["msmt"]["low_p"][0]["exact"] / self.saved["flag"]["low_p"][0]["exact"]
        self.assertAlmostEqual(ratio, 4.302300114177725, places=12)

    def test_order_decomposition_properties(self):
        for mode in ("flag", "msmt"):
            d = self.decomp[mode]
            G = d["total_labels"]
            N = len(d["total_k"]) - 1
            self.assertEqual(d["total_k"][0], G)     # no faulty gate: one path x product
            self.assertEqual(d["total_k"][N], G)     # every gate faulty: one path x product
            self.assertEqual(d["accepted_k"][0], G)  # the clean shot is always accepted
            self.assertEqual(d["accepted_failed_k"][0], 0)
            self.assertEqual(d["accepted_failed_k"][1], 0)  # single accepted faults correct
            self.assertEqual(d["accepted_failed_k"][2] > 0, True)  # leading term
            # The stabilizer-measurement circuit accepts every shot.
            if mode == "msmt":
                self.assertEqual(d["accepted_k"], d["total_k"])
            # every accepted+failure path is also an accepted path
            self.assertTrue(all(f <= a for f, a in
                                zip(d["accepted_failed_k"], d["accepted_k"])))

    def test_removing_high_order_failures_enters_only_low_flag_points(self):
        d = self.decomp["flag"]
        N = len(d["total_k"]) - 1
        flag_gates = zf.build_circuit(json.loads(zf.FIG.read_text())["flag"])
        self.assertEqual(len(flag_gates), N)
        entered = []
        for i, row in enumerate(self.saved["flag"]["points"]):
            if row["within_tolerance"]:
                continue
            pa = zf.point_analysis(row["p"], N, d)
            no_lo, no_hi, _ = zf.tolerance_band(pa["q_no_high"], pa["acceptance"])
            if no_lo <= row["paper"] <= no_hi:
                entered.append(i)
        self.assertEqual(entered, [9, 10, 11])

    def test_common_retained_fraction(self):
        result = zf.run()
        self.assertTrue(all(not Path(s).is_absolute() for s in result["model"]["sources"]))
        points = result["points"]["flag"]
        low, high = result["summary"]["flag_common_retained_all"]
        self.assertAlmostEqual(low, .7896766519293935)
        self.assertAlmostEqual(high, .8255284694801996)
        for t in (0., low-1e-6, low+1e-6, .8, high-1e-6, high+1e-6, 1.):
            passes = []
            for row in points:
                estimate = row["q_no_high"]*(1-t)+t*row["exact"]
                lo, hi, _ = zf.tolerance_band(estimate, row["acceptance"])
                passes.append(lo <= row["paper"] <= hi)
                a, b = row["retained_interval"]
                self.assertEqual(passes[-1], a <= t <= b)
            self.assertEqual(all(passes), low <= t <= high)
        self.assertEqual(zf.retained_interval(.1, .1, 1., .1), [0., 1.])
        self.assertEqual(zf.retained_interval(.1, .1, 1., .2), [])


if __name__ == "__main__":
    unittest.main()
