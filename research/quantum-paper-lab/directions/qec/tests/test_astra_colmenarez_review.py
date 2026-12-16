import hashlib
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import astra_colmenarez_review as review


class ReviewTests(unittest.TestCase):
    def test_lattice(self):
        for d in range(3, 12, 2):
            g = review.geometry(d)
            self.assertEqual((g["data"], g["checks"], g["cx"]),
                             (d*d, (d*d-1)//2, 2*d*(d-1)))
            self.assertEqual(g["degree1"], 2*d)
            self.assertEqual(g["idle_slots"], 2*(d-1))

    def test_even_distance(self):
        with self.assertRaises(ValueError):
            review.geometry(4)

    def test_boundary_stabilizer(self):
        self.assertEqual(review.phase_classes(2), {0: 14, 1: 16})

    def test_bulk_hooks(self):
        self.assertEqual(review.phase_classes(4), {0: 20, 1: 32, 2: 8})

    def test_rx_and_idle(self):
        self.assertEqual(review.exposure(11, 0), 144)
        self.assertEqual(review.exposure(11, internal_idle=20), 285)
        with self.assertRaises(ValueError):
            review.exposure(11, internal_idle=21)

    def test_conditional_tail(self):
        self.assertAlmostEqual(review.conditional_tail(2, 3, 0, 3), 3/15)

    def test_merged(self):
        rows = review.compare()
        self.assertEqual(len(rows), 362)
        self.assertEqual(rows[review.TARGET]["local"], 167/55_000_000)
        self.assertEqual(rows["rotated", "UE", 3, 5]["local"], 24979/55_000_000)
        self.assertEqual(sum(abs(r["delta"]) > r["limit"] for r in rows.values()), 1)

    def test_zero_rate(self):
        self.assertEqual(review.interval(dict(d=3, figure=.01, limit=.02, local=0)),
                         (0., math.inf))

    def test_controls(self):
        m, low = review.review()
        self.assertEqual(len(low), 29)
        self.assertLess(m["target"]["rx_max"], m["rx_control_interval"][0])
        self.assertLess(m["target"]["r_max"], m["control_interval"][0])
        self.assertGreater(m["target"]["r_max"], m["d11_control_interval"][0])
        self.assertLess(m["required_r"], m["d11_control_interval"][0])
        for r in low:
            if r["d"] == 11 and r["index"] in (6, 7):
                self.assertLess(r["center_transfer"], r["figure"]-r["limit"])

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            review.main(out)
            run = json.loads((out / "run.json").read_text())
            self.assertEqual((run["status"], run["exit_code"]), ("passed", 0))
            for name in ("metrics.json", "comparison.csv"):
                digest = hashlib.sha256((out / name).read_bytes()).hexdigest()
                self.assertEqual(run["sha256"][name], digest)
