"""Analytic boundary cases and archived-data checks; Python standard library."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1]/"scripts/detection_joint.py"
spec = importlib.util.spec_from_file_location("joint", SCRIPT)
joint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(joint)


class JointTest(unittest.TestCase):
    def test_inverse_threshold_endpoints(self):
        for kind in ("fp", "fn"):
            band = (0.007, 0.013)
            lo, hi = joint.threshold_band(3., 2., band, kind)
            def probability(t):
                return joint.tails(3., 2., 3., 2., t)[0 if kind == "fp" else 1]
            expected = band[::-1] if kind == "fp" else band
            for t, p in zip((lo, hi), expected):
                self.assertAlmostEqual(probability(t), p, places=14)
            self.assertLess(lo, hi)

    def test_known_equal_variance_threshold(self):
        p = joint.NORMAL.cdf(-2.)
        a = joint.threshold_band(0., 1., (p,p), "fp")
        b = joint.threshold_band(4., 1., (p,p), "fn")
        self.assertAlmostEqual(a[0], 2.)
        self.assertAlmostEqual(b[0], 2.)
        self.assertAlmostEqual(joint.signal_band((p,p),(p,p),(1.,1.),(1.,1.))[0],4.)
        self.assertEqual(joint.intersect([(1,2),(3,4)]),(3,2))

    def test_variance_sign_reversal(self):
        # FP>1/2 reverses the empty-sigma contribution; endpoints must still enclose it.
        lo, hi = joint.signal_band((0.7,0.8),(0.1,0.2),(1.,4.),(4.,9.))
        for fp in (0.7,0.75,0.8):
            for fn in (0.1,0.15,0.2):
                for sd0 in (1.,1.5,2.):
                    for sd1 in (2.,2.5,3.):
                        d = -sd0*joint.NORMAL.inv_cdf(fp)-sd1*joint.NORMAL.inv_cdf(fn)
                        self.assertLessEqual(lo, d+1e-14)
                        self.assertGreaterEqual(hi, d-1e-14)

    def test_invalid_inputs_and_extreme_tail(self):
        with self.assertRaises(ValueError):
            joint.threshold_band(0,0,(0.1,0.2),"fp")
        with self.assertRaises(ValueError):
            joint.signal_band((0.1,0.2),(0.1,0.2),(0,1),(1,2))
        self.assertGreater(joint.tails(0,1,10,1,9)[0],0)
        self.assertAlmostEqual(joint.tails(0,1,10,1,9)[0],1.1285884059538422e-19,delta=1e-32)

    def test_archive_and_cli(self):
        metrics, rows = joint.evaluate()
        self.assertEqual(len(rows),64)
        self.assertEqual(len({(r["method"],r["exposure_ms"]) for r in rows}),64)
        self.assertEqual(metrics["joint"],6)
        self.assertFalse(metrics["paper_reproduced"])
        self.assertTrue(all(not m["alpha"]["feasible"] and not m["z"]["feasible"]
                            for m in metrics["methods"].values()))
        r = next(r for r in rows if r["method"]=="gn81" and r["exposure_ms"]==20)
        self.assertEqual(r["gaussian_fn_count"],1166)
        self.assertAlmostEqual(r["gaussian_fn_observed"],1166/88214)
        self.assertGreater(r["gaussian_fn_gaussian_minus_observed"],0.003)
        self.assertGreater(r["threshold_gap"],12.)
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)/"metrics.json"
            cmd = [sys.executable,"-B",str(SCRIPT),"--output",str(dest)]
            subprocess.run(cmd,check=True)
            before = dest.read_bytes(),dest.with_name("comparison.csv").read_bytes()
            self.assertEqual(json.loads(before[0]),metrics)
            self.assertNotIn(b"\r",before[1])
            self.assertNotIn(directory.encode(),before[0])
            self.assertNotIn(b"seconds",before[0])
            with dest.with_name("comparison.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),64)
            subprocess.run(cmd,check=True)
            self.assertEqual(before,(dest.read_bytes(),dest.with_name("comparison.csv").read_bytes()))


if __name__ == "__main__":
    unittest.main()
