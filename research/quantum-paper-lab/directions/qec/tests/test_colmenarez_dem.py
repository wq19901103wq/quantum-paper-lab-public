import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import colmenarez_dem as dem


class PairedDecoding(unittest.TestCase):
    def setUp(self):
        self.obj = json.loads((dem.DATA / "paired.json").read_text())

    def test_counts_from_each_error_pattern(self):
        for row in dem.summarize(self.obj):
            bit = dem.MODES.index(row["mode"])
            patterns = [
                (k, n)
                for s in self.obj["streams"]
                if s["index"] == row["index"]
                for k, n in enumerate(s["hist"])
            ]
            self.assertEqual(
                row["errors"], sum(n for k, n in patterns if (k >> bit) & 1)
            )
            self.assertEqual(
                row["added"] + row["corrected"],
                sum(n for k, n in patterns if (k ^ (k >> bit)) & 1),
            )
            self.assertEqual(row["within"], row["index"] != 5)
            self.assertEqual(row["journal_within"], row["within"])

    def test_only_order_never_changes_prediction(self):
        for s in self.obj["streams"]:
            self.assertEqual(
                sum(n for k, n in enumerate(s["hist"]) if k not in (0, 3, 12, 15)), 0
            )

    def test_repeated_stream_rejected(self):
        self.obj["streams"][0] = self.obj["streams"][1]
        with self.assertRaises(ValueError):
            dem.summarize(self.obj)

    def test_total_preserving_error_detected(self):
        h = self.obj["streams"][0]["hist"]
        h[0] -= 1
        h[1] += 1
        with self.assertRaises(ValueError):
            dem.summarize(self.obj)

    def test_tally(self):
        import numpy as np

        class Model:
            def __init__(self, k):
                self.k = k

            def decode_batch(self, events):
                return events[:, self.k : self.k + 1]

        events = np.array([[bool(i & (1 << b)) for b in range(4)] for i in range(16)])
        flips = np.ones((16, 1), dtype=bool)
        h = dem.tally(events, flips, [Model(b) for b in range(4)])
        np.testing.assert_array_equal(h, np.ones(16))
