"""Regression tests at the boundaries between training, decoding, and counting."""

import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts/miao"))
import compare  # noqa: E402
import matching  # noqa: E402
import repeats  # noqa: E402
import sim  # noqa: E402
import extend  # noqa: E402

RESULTS = QEC / "results/miao-20261229"


class Counting(unittest.TestCase):
    def test_residual_and_denominator(self):
        row = dict(method="wBP4", types=[7, 3, 5, 6], frames=21, failures=11)
        self.assertEqual(compare.estimate(row), 0.3)
        self.assertIsNone(compare.estimate(dict(row, types=[0, 0, 5, 6])))
        self.assertEqual(compare.estimate(dict(row, method="BP4")), 11 / 21)

    def test_resume_is_the_same_random_stream(self):
        class Fake:
            n, L, ep = 12, 1, 0.1

            def decode(self, errors, goal):
                return errors[:, 0]

        a = sim.trial(Fake(), "d4", "BP4", 0.01, 1033)
        b = sim.trial(Fake(), "d4", "BP4", 0.01, 6031, previous=a)
        self.assertEqual(b, sim.trial(Fake(), "d4", "BP4", 0.01, 6031))

    def test_parallel_stop_at_300th_failure(self):
        class Fake:
            n, L, ep = 12, 1, 0.1

            def decode(self, errors, goal=0):
                arr = errors[:, 0]
                bad = np.flatnonzero(arr >= 2)
                if goal and len(bad) >= goal:
                    return arr[: bad[goal - 1] + 1]
                return arr

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(extend, "Decoder", return_value=Fake()),
        ):
            folder = Path(tmp)
            path = folder / "data/d4-BP4-0.1.json"
            path.parent.mkdir()
            first = sim.trial(Fake(), "d4", "BP4", 0.1, 113)
            path.write_text(json.dumps(first))
            for stop in (801, 9000, 9000):
                extend.extend(None, folder, "d4", "BP4", 0.1, stop, 127, 3)
                self.assertEqual(
                    json.loads(path.read_text()),
                    sim.trial(Fake(), "d4", "BP4", 0.1, stop),
                )
            self.assertEqual(json.loads(path.read_text())["failures"], 300)

    def test_interrupted_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "decode.so").touch()
            with patch.object(repeats.subprocess, "run", side_effect=InterruptedError):
                for _ in range(2):
                    with self.assertRaises(InterruptedError):
                        repeats.repeat(folder, folder, "python", 1)

    def test_quotient(self):
        h = np.array([[1, 0, 0, 1], [0, 1, 1, 0]])
        g = np.vstack((h, h[0] ^ h[1], [1, 0, 0, 0], [0, 1, 0, 0]))
        np.testing.assert_array_equal(matching.logical(h, g), g[-2:])


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((RESULTS / "metrics.json").read_text())
        cls.rows = cls.data["records"]
        cls.lookup = {(r["code"], r["method"], r["x"]): r for r in cls.rows}

    def test_counts(self):
        self.assertEqual(len(self.lookup), 485)
        for row in self.lookup.values():
            if "types" in row:
                self.assertEqual(sum(row["types"]), row["frames"])
                self.assertEqual(sum(row["types"][2:]), row["failures"])
            else:
                a, b = row["sectors"]
                self.assertTrue(max(a, b) <= row["failures"] <= a + b)
            if row["method"].startswith("w"):
                self.assertEqual(row["frames"], 3000)
            else:
                self.assertEqual(row["failures"], 300)

    def test_training(self):
        seeds = {f["seed"]: f for f in self.data["fits"]}
        self.assertEqual(len(seeds), 11)
        totals = {s: 0 for s in seeds}
        with (RESULTS / "training.csv").open() as f:
            for row in csv.DictReader(f):
                seed = int(row["seed"])
                i = totals[seed]
                n = 2000 if int(row["iterations"]) == 25 else 200
                self.assertEqual(int(row["batch"]), i + 1)
                self.assertAlmostEqual(float(row["lr"]), 1 - 0.9 * i / n)
                totals[seed] += 1
        self.assertEqual(sum(totals.values()), 9400)
        self.assertEqual(totals, {s: r["batches"] for s, r in seeds.items()})

    def test_reversal(self):
        plain = compare.estimate(self.lookup["d10", "opt", 0.045])
        for r in self.data["repeats"] + [self.lookup["d10", "NOBP4", 0.045]]:
            self.assertEqual(r["failures"], 300)
            self.assertGreater(compare.estimate(r), plain)
        self.assertLess(compare.estimate(self.lookup["d10", "NOBP64", 0.045]), plain)
        self.assertFalse(self.data["paper_reproduced"])

    def test_paper_and_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cmp.csv"
            compare.compare(self.rows, p)
            self.assertEqual(p.read_bytes(), (RESULTS / "comparison.csv").read_bytes())
            with p.open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 594)
            self.assertEqual(sum(bool(r["measured"]) for r in rows), 440)
            mw = {r["x"] for r in rows if r["method"] == "MWPM"}
            neural = {
                r["x"] for r in rows if r["fig"] == "9" and r["method"] == "NOBP4"
            }
            self.assertEqual(mw & neural, {"0.015", "0.15"})
            self.assertEqual(self.lookup["d8", "MWPM", 0.015]["sectors"], [144, 156])
