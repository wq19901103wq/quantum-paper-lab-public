import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import snap_matched as snap


class MatchedTest(unittest.TestCase):
    def test_angle_pairing(self):
        a = np.arange(1000, dtype=float)
        snap.check_angles(a, a.copy())
        for other in [a[::-1], a[:999], a + 1e-8]:
            with self.assertRaises(ValueError):
                snap.check_angles(a, other)
        a[2] = np.nan
        with self.assertRaises(ValueError):
            snap.check_angles(a, a)

    def test_history(self):
        log = json.loads((snap.FIXED / "training.json").read_text())
        self.assertEqual(log["seed"], snap.SEED)
        self.assertEqual([r["round"] for r in log["history"]], list(range(1, 11)))
        self.assertEqual(log["max_abs_drift"], {"coefficients": 0, snap.LOSS: 0})
        self.assertAlmostEqual(log["dev_mse"], 0.05132013583511741)
        with np.load(snap.FIXED / "finetuned.npz") as a:
            self.assertEqual(a["coefficients"].shape, (1000, 32))

    def test_paired_results(self):
        with tempfile.TemporaryDirectory() as name:
            out = Path(name) / "metrics.json"
            snap.compare(snap.FIXED, out)
            m = json.loads(out.read_text())
            self.assertEqual(m, json.loads((snap.FIXED / "metrics.json").read_text()))
            with out.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1000)
            self.assertEqual(
                sum(float(r["kd"]) < float(r["finetuned"]) for r in rows), 165
            )
            self.assertAlmostEqual(
                m["kd"]["mean"] - m["finetuned"]["mean"], m["kd_minus_finetuned"]
            )
            self.assertFalse(m["same_direction"])
            self.assertLess(m["kd"]["mean"], m["baseline"]["mean"])

    def test_invalid_losses(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            with np.load(snap.FIXED / "finetuned.npz") as a:
                angles = a["angles"]
            for bad in [np.ones(999), np.full(1000, np.nan), np.full(1000, 1.01)]:
                np.savez(folder / "finetuned.npz", angles=angles, **{snap.LOSS: bad})
                with self.assertRaisesRegex(ValueError, "infidelity"):
                    snap.compare(folder, folder / "metrics.json")
