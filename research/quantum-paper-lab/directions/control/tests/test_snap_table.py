"""Offline tests; only Python standard library is required."""
import csv
import importlib.util
import json
import math
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/snap_table.py"
spec = importlib.util.spec_from_file_location("snap_table", SCRIPT)
snap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snap)


def row(index=0):
    result = dict(model="mlp_514", index=index, angle_rad=(index + .5)/1000,
                  before_error=.2, after_error=.1)
    for k in range(32):
        result.update({f"label_{k}": 2., f"before_{k}": 2.5, f"after_{k}": 3.})
    return result


class TableTests(unittest.TestCase):
    def test_exhaustive_widths(self):
        for total in (514, 4308):
            brute = [(a, b) for a in range(1, total // 2)
                     for b in range(1, total // 33)
                     if snap.parameter_count(a, b) == total]
            self.assertEqual(snap.candidates(total), brute)
            self.assertEqual(snap.widths(total),
                             min(brute, key=lambda x: (abs(x[0]-x[1]), x)))
        self.assertEqual(snap.widths(514), (104, 2))
        self.assertEqual(snap.widths(4308), (134, 24))
        with self.assertRaises(ValueError):
            snap.widths(1)

    def test_mse_is_raw_and_all_coefficients(self):
        r = row()
        self.assertEqual(snap.summarize([r])["test_mse"], .25)
        r["before_31"] = 3.
        self.assertEqual(snap.summarize([r])["test_mse"], (31*.25+1)/32)

    def test_bad_predictions(self):
        for field, value in (("label_0", math.nan), ("after_0", math.inf),
                             ("after_error", -1e-9), ("before_error", 1.1),
                             ("angle_rad", math.pi)):
            r = row()
            r[field] = value
            with self.assertRaises(ValueError):
                snap.summarize([r])
        with self.assertRaises(ValueError):
            snap.summarize([])
        with self.assertRaises(ValueError):
            snap.summarize([row(), row()])

    def test_archive_recompute(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            rows = []
            for name in snap.PAPER:
                for i in range(1000):
                    r = row(i)
                    r["model"] = name
                    rows.append(r)
            pred = dest / "predictions.csv"
            snap.write_csv(pred, list(rows[0]), rows)
            out = dest / "metrics.json"
            snap.compare(pred, out, {"seed": snap.SEED})
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["paper_reproduced"])
            self.assertEqual(result["results"]["mlp_4308"]["test_mse"], .25)
            self.assertEqual(len(result["comparison"]), 6)
            self.assertEqual(result["comparison"][0]["tolerance"], .000101*.05+.0000005)
            for p in (pred, out, dest / "comparison.csv"):
                self.assertNotIn(b"\r", p.read_bytes())
            before = out.read_bytes()
            snap.compare(pred, out, {"seed": snap.SEED})
            self.assertEqual(before, out.read_bytes())
            rows[-1]["angle_rad"] = .123
            snap.write_csv(pred, list(rows[0]), rows)
            with self.assertRaises(ValueError):
                snap.compare(pred, out, {})

    def test_trace_observes_epochs_and_restores_tracer(self):
        import sys

        def train():
            best_dev = float("inf")
            for epoch in range(50):
                dev = 1 / (epoch + 1)
                if dev < best_dev:
                    best_dev = dev
            return best_dev

        previous = sys.gettrace()
        result, history = snap.traced_train(train)
        self.assertEqual(result, .02)
        self.assertEqual(len(history), 50)
        self.assertEqual(history[-1]["normalized_dev_mse"], .02)
        self.assertIs(sys.gettrace(), previous)

    def test_json_forbids_nan(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                snap.dump(Path(tmp)/"bad.json", {"bad": math.nan})


if __name__ == "__main__":
    unittest.main()
