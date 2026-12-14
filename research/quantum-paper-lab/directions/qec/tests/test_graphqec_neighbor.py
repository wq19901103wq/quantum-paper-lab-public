import copy
from collections import Counter
from itertools import product
from pathlib import Path
import random
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import graphqec_neighbor as n


class NeighborTests(unittest.TestCase):
    def test_weighted_enumeration(self):
        sets = list(n.multisets(8))
        self.assertEqual(len(sets), 6435)
        self.assertEqual(sum(w for _, w in sets), 8**8)
        for size in range(1, 5):
            streams = [(i, 10) for i in range(size)]
            brute = Counter(n.rate(sum(streams[i][0] for i in ix), 10*size)
                            for ix in product(range(size), repeat=size))
            self.assertEqual(n.distribution(streams), sorted(brute.items()))

    def test_product_quantiles(self):
        rng = random.Random(n.SEED)
        for _ in range(12):
            a = n.distribution([(rng.randrange(12), 10) for _ in range(3)])
            b = n.distribution([(rng.randrange(12), 10) for _ in range(3)])
            brute = Counter()
            for x, wx in a:
                for y, wy in b:
                    brute[(y-x)/0.0005] += wx*wy
            self.assertEqual(n.independent_interval(a, b, 0.0005),
                             n.interval(sorted(brute.items())))

    def test_boundaries(self):
        self.assertEqual(n.rate(0, 10), 0)
        self.assertEqual(n.rate(60, 10), 0.5)
        self.assertEqual(n.interval(n.distribution([(0, 10)]*8)), [0, 0])
        for total, shots in [(-1, 10), (61, 10), (0, 0), (float("nan"), 10)]:
            with self.assertRaises(ValueError):
                n.rate(total, shots)
        self.assertEqual(n.interval([(0, 25), (1, 950), (2, 25)]), [0, 1])

    def test_archived_locked(self):
        row, result, cfg = n.validate(n.band.BAND/"locked", 0.005)
        self.assertEqual(result["verdict"], "outside")
        self.assertAlmostEqual(result["local_per_round"], 0.007096570966315385)
        dist = n.distribution(n.streams(row))
        self.assertEqual(sum(w for _, w in dist), 8**8)
        low, high = n.interval(dist)
        self.assertLess(low, result["local_per_round"])
        self.assertGreater(high, result["local_per_round"])
        self.assertGreater(low, result["author_per_round"])
        for key in ("failed_qubits", "failed_shots", "per_round"):
            bad = copy.deepcopy(row)
            bad[key] += 1
            with self.assertRaises(ValueError):
                n.band.compare(bad)

    def test_two_decoded_points_and_slope(self):
        raw = n.band.ROOT/"graphqec-neighbor-20261215/raw"
        result = n.calculate(raw)
        a, b = result["records"]
        self.assertEqual((b["failed_shots"], b["failed_qubits"]), (9594, 58330))
        self.assertIsNone(b["paper_table1_center"])
        self.assertEqual(b["verdict"], "outside")
        self.assertEqual(a["paper_table1_center"], .00665)
        slope = result["slope"]
        self.assertAlmostEqual(slope["local"], (n.rate(58330, 80000)-n.rate(39453, 80000))/.0005)
        self.assertFalse(result["paper_reproduced"])
        self.assertNotIn(str(raw.resolve()), json.dumps(result))
        for name in ("paired_interval", "independent_interval"):
            lo, hi = slope[name]
            self.assertLess(lo, slope["author_csv"])
            self.assertLess(slope["local"], hi)

    def test_missing_new_data(self):
        with self.assertRaises(FileNotFoundError):
            n.calculate(Path("/nonexistent-graphqec-neighbor-input"))

    def test_reject_changed_run_and_counts(self):
        source = n.band.BAND/"locked"
        run = n.band.read(source/"run.json")
        row = n.band.read(source/"metrics.json")
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            folder = Path(tmp)
            def save(r, m):
                (folder/"run.json").write_text(json.dumps(r), encoding="utf-8")
                (folder/"metrics.json").write_text(json.dumps(m), encoding="utf-8")
            for key in ("stim", "ldpc", "commit", "status", "source_csv_sha256"):
                changed = copy.deepcopy(run)
                changed[key] = "wrong"
                save(changed, row)
                with self.assertRaises(ValueError):
                    n.validate(folder, 0.005)
            for key in ("author_failed_qubits", "author_failed_shots", "author_per_round",
                        "failed_qubits", "shots"):
                changed = copy.deepcopy(row)
                changed["records"][0][key] += 1
                save(run, changed)
                with self.assertRaises(ValueError):
                    n.validate(folder, 0.005)
            changed = copy.deepcopy(row)
            changed["records"][0]["ranks"][0]["seed"] += 1
            save(run, changed)
            with self.assertRaises(ValueError):
                n.validate(folder, 0.005)

    def test_cli_format_only_mock_not_simulation(self):
        # Output plumbing fixture, never represented as a new decoded point.
        fixture = dict(paper_reproduced=False,
                       records=[dict(p=0.005, paper_reproduced=False, label="格式测试")])
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp)/"metrics.json"
            with patch.object(n, "calculate", return_value=fixture), patch.object(
                    sys, "argv", ["neighbor", "--raw", tmp, "--output", str(output)]):
                n.main()
            for name in ("metrics.json", "comparison.csv"):
                data = (Path(tmp)/name).read_bytes()
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"\n"))
                data.decode("utf-8")
            self.assertFalse(json.loads(output.read_text())["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
