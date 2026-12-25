import base64
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cavalcanti_steering_criteria as ce


class CavalcantiEPRSteering(unittest.TestCase):
    def test_werner_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        wt = res["werner_thresholds"]
        # With the committed fig2-eps.json cache the full paper is reproduced.
        self.assertTrue(res["paper_reproduced"])
        self.assertTrue(res["local_checks_passed"])
        self.assertAlmostEqual(wt["ineq39_computed"], (math.sqrt(5.0) - 1.0) / 2.0, places=12)
        self.assertAlmostEqual(wt["ineq66_computed"], 1.0 / math.sqrt(3.0), places=12)
        self.assertAlmostEqual(wt["ineq64_computed"], 1.0 / math.sqrt(2.0), places=12)
        self.assertAlmostEqual(wt["separability_ppt_computed"], 1.0 / 3.0, places=12)
        self.assertAlmostEqual(wt["ineq57_computed"], 1.0 / math.sqrt(3.0), places=12)

    def test_eq57_inferred_spin_variances(self):
        # At mu=0.6 each inferred spin variance is (1 - 0.6**2)/4 = 0.16.
        values = ce.werner_steering_values(0.6)
        self.assertAlmostEqual(values["lhs57"], 0.48, places=12)
        self.assertAlmostEqual(values["rhs57"], 0.5, places=12)
        self.assertLess(values["lhs57"], values["rhs57"])
        values = ce.werner_steering_values(0.5)
        self.assertAlmostEqual(values["lhs57"], 0.5625, places=12)
        self.assertGreater(values["lhs57"], values["rhs57"])

    def test_eq64_normalized_witness(self):
        # 0.65 is below the two-setting threshold even though 2*0.65 > 1.
        ratios = ce.werner_ratios(0.65)
        self.assertAlmostEqual(ratios["v64"], 0.9192388155425118, places=12)
        self.assertLess(ratios["v64"], 1.0)

    def test_gimp_raster_eps_decoder(self):
        # Round-trip: mixed literal/repeat RunLengthDecode + folded ASCII85 lines.
        img = np.zeros((3, 6, 3), dtype=np.uint8)
        img[0, 1] = (255, 0, 0)
        img[1, 2] = (0, 128, 0)
        img[1, 3] = (0, 0, 255)
        img[2, :] = (9, 128, 200)  # exercises the 128-valued pixel vs EOD branch
        h, w, _ = img.shape
        lines = []
        for y in range(h):
            for ch in range(3):
                row = bytes(img[y, :, ch])
                if len(set(row)) == 1:
                    # one repeat run of w copies + EOD
                    payload = bytes([257 - w]) + row[:1] + bytes([128])
                else:
                    payload = bytes([w - 1]) + row + bytes([128])
                encoded = base64.a85encode(payload, adobe=True)
                # fold the ASCII85 string across two lines mid-way
                cut = max(1, len(encoded) // 2)
                lines.append(encoded[:cut])
                lines.append(encoded[cut:])
        eps = (
            b"%!PS-Adobe-3.0 EPSF-3.0\n% Image geometry\n"
            + f"{w} {h} 8\n".encode()
            + b"[ "
            + f"{w} 0 0 {h} 0 0 ".encode()
            + b"]\ntrue 3\ncolorimage\n"
            + b"\n".join(lines)
            + b"\n%%EndData\n"
        )
        decoded = ce.decode_gimp_raster_eps(eps)
        np.testing.assert_array_equal(decoded, img)

    def test_fig2_digitized_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        report = res["fig2_report"]
        self.assertTrue(report["all_curves_agree"])
        for name, min_runs in (("red", 500), ("green", 300), ("blue", 300)):
            curve = report["curves"][name]
            self.assertGreaterEqual(curve["runs"], min_runs)
            self.assertEqual(curve["passed"], curve["runs"])
        self.assertEqual(report["x_tick_px"], [73, 197, 321, 445, 569, 694])
        self.assertGreater(report["curves"]["red"]["clipped_runs_skipped"], 0)

    def test_fig2_verdict_recomputed_from_cache(self):
        # The cached extraction must be re-judged with the current criterion:
        # inflated coverage minimums or a shifted curve must fail.
        cached = json.loads((ce.BASE / "fig2-eps.json").read_text())
        strict = ce.evaluate_fig2(cached, min_runs={"red": 10**9, "green": 10**9, "blue": 10**9})
        self.assertFalse(strict["all_curves_agree"])
        tampered = dict(cached)
        tampered["points"] = dict(cached["points"])
        tampered["points"]["red"] = [[n, m + 0.05, k] for n, m, k in cached["points"]["red"]]
        shifted = ce.evaluate_fig2(tampered)
        self.assertFalse(shifted["all_curves_agree"])
        self.assertFalse(shifted["curves"]["red"]["agrees"])

    def test_run_cache_path_uses_current_criterion(self):
        # Patching the module criterion must flip the run()-level verdict on
        # the cached path: a stale pass cannot be recycled.
        saved = ce.FIG2_MIN_RUNS
        try:
            ce.FIG2_MIN_RUNS = {name: 10**9 for name in saved}
            with tempfile.TemporaryDirectory() as tmp:
                res = ce.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["fig2_report"]["all_curves_agree"])
            self.assertFalse(res["paper_reproduced"])
        finally:
            ce.FIG2_MIN_RUNS = saved
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])

    def test_cv_ordering(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        self.assertLess(res["cv_max_variance_diff"], 1e-12)
        self.assertTrue(res["cv_ordering_sep_lt_mult_lt_add"])
        at_one = next(row for row in res["cv_boundaries"] if row["nbar"] == 1.0)
        self.assertAlmostEqual(at_one["add"], 0.8838834764831844, places=12)
        for row in res["cv_boundaries"]:
            self.assertLess(row["sep"], row["mult"])
            self.assertLess(row["mult"], row["add"])


if __name__ == "__main__":
    unittest.main()
