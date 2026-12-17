import csv
import json
import math
import statistics
import tempfile
import unittest
from pathlib import Path

from scripts import fern_steane_high as high


class HighTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        context = high.kernel()
        cls.exe = context.__enter__()
        cls.addClassCleanup(context.__exit__, None, None, None)

    def test_walsh_against_binary_enumeration(self):
        for q in (0, 0.003, 0.10961, 0.25, 0.5):
            law = [(1, q)]
            rows = high.bits.branch(law, [0]*7)
            expected = math.fsum((a+b)*high.bits.entropy(b/(a+b))
                                 for a, b in rows if a+b)
            self.assertAlmostEqual(high.sample(self.exe, law, 3, 3, 1, 17)[0],
                                   expected, places=12)

    def test_recursive_law(self):
        # One deterministic input class gives exactly two posterior classes.
        # Average the next lift against the exact second-level entropy.
        h = high.sample(self.exe, [(1, 0.11)], 4, 13, 8, 77)
        self.assertAlmostEqual(statistics.fmean(h), high.bits.level_entropy(0.11, 2),
                               delta=0.0002)

    def test_shift_replay_and_reference(self):
        law = high.bits.channels(0.109599601207, 2)
        self.assertEqual(len(law), 28)
        h = high.sample(self.exe, law, 3, 15, 5, 42)
        self.assertEqual(h, high.sample(self.exe, law, 3, 15, 5, 42))
        self.assertGreater(statistics.stdev(h), 0)
        self.assertAlmostEqual(statistics.fmean(h), 0.5, delta=0.00008)

    def test_gates(self):
        def line(r):
            return [0.5+(p-r)*0.2 for p in high.POINTS]
        self.assertTrue(high.summarize(4, [line(10.9614)]*4)["passed"])
        self.assertFalse(high.summarize(4, [line(10.96151)]*4)["passed"])
        noisy = high.summarize(4, [line(10.960), line(10.962)]*2)
        self.assertAlmostEqual(noisy["se_pp"], 0.001/math.sqrt(3))
        self.assertFalse(noisy["passed"])

    def test_record(self):
        path = Path(__file__).resolve().parents[1]/"results/fern-steane-high-20261217/metrics.json"
        data = json.loads(path.read_text())
        self.assertEqual([r["level"] for r in data["comparisons"]], [4,5,6,7])
        for row in [data["validation"], *data["comparisons"], *data["pilot"]]:
            self.assertEqual(len(row["entropy_batches"]), high.BATCHES)
            fresh = high.summarize(row["level"], row["entropy_batches"],
                                   row["tuples_per_level3_node"].bit_length()-1)
            for k in ("calculated_percent", "three_se_pp", "delta_percentage_points"):
                self.assertAlmostEqual(row[k], fresh[k], places=12)
            self.assertEqual(row["passed"], fresh["passed"])
        with tempfile.TemporaryDirectory() as tmp:
            high.write_results(Path(tmp)/"metrics.json", data)
            content = (Path(tmp)/"comparison.csv").read_bytes()
            self.assertNotIn(b"\r", content)
            self.assertEqual(len(list(csv.DictReader(content.decode().splitlines()))), 4)


if __name__ == "__main__":
    unittest.main()
