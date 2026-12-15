"""Tests of calibration, paired totals and the published numerical tables."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_aperture as a


class ApertureTest(unittest.TestCase):
    def test_held_out_labels_do_not_choose_threshold(self):
        scores = np.tile([0.0, 1.0, 2.0, 3.0], (120, 1))
        y = scores > 1
        y[20:] = ~y[20:]
        threshold, err = a.split_gn(scores, y)
        self.assertEqual(threshold, 1.5)
        np.testing.assert_array_equal(err, np.full((100, 2), 2))

    def test_intercept_not_a_calibration_factor(self):
        x = np.array(a.TIMES) / 1000
        m = np.column_stack((30 + x, 37 + 401 * x, np.ones((12, 2))))
        gain, slope = a.scales(m)
        self.assertAlmostEqual(slope, 44.0)
        self.assertAlmostEqual(gain, 2881 / (400 + 7 * x.sum() / (x @ x)))
        with self.assertRaises(ValueError):
            a.scales(m[:, [1, 0, 2, 3]])

    def test_shared_frame_errors_cancel(self):
        base = np.arange(1600).reshape(8, 100, 2) % 15
        self.assertEqual(a.paired(base + 1, base)["normal95"], [1600, 1600])
        changed = base.copy()
        changed[2, 1, 1] += 1
        d = a.paired(changed, base)
        self.assertAlmostEqual(d["se"], 1)
        self.assertEqual(d["total"], 1)

    def test_replay_old_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            a.run(a.RUN / "moments.npz", out / "metrics.json")
            rows = a.read(out / "comparison.csv")
            rates = a.read(out / "rates.csv")
            stat = json.loads((out / "metrics.json").read_text())
        checks = stat["common_gain_per_exposure"]
        self.assertEqual(len(checks), 12)
        twenty = next(item for item in checks if item["ms"] == 20)
        self.assertGreater(twenty["lower"], twenty["upper"])
        self.assertEqual(len(rows), 168)
        self.assertEqual(len(rates), 24)
        self.assertEqual(sum(stat["iterations_1_to_8"]), 1440)
        old = {
            (r["variant"], r["kind"], r["exposure_ms"]): r
            for r in a.read(a.BASE / "variance.csv")
            if float(r["fill"]) == 0.5
        }
        for r in rows:
            if r["method"] in a.OLD:
                ref = old[r["method"], r["kind"], r["ms"]]
                self.assertAlmostEqual(
                    float(ref["simulated"]), float(r["simulated"]), places=9
                )
                self.assertEqual(ref["within"], r["within"])
        for r in rates:
            self.assertEqual(int(r["fp_n"]) + int(r["fn_n"]), 160000)
            self.assertEqual(int(r["joint"]), int(r["fp_hit"]) * int(r["fn_hit"]))
        for name in ("gn_paper", "sr_npr"):
            c = stat["classification"]
            self.assertEqual(
                c["gn81"]["errors"] - c[name]["errors"],
                stat["gn81_minus_" + name]["total"],
            )


if __name__ == "__main__":
    unittest.main()
