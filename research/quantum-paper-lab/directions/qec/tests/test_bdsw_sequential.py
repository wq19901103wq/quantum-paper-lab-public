"""Check the packed kernel against literal trial streams and the archived blocks."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_sequential as b


class SequentialTests(unittest.TestCase):
    def test_trial_streams(self):
        with TemporaryDirectory() as td:
            exe = Path(td) / "sample"
            b.build(exe)
            for batch, start, n in [
                (0, 1, 6),
                (0, 110032, 5),
                (1, 47447461, 9),
                (1, 657845774, 7),
            ]:
                seed, _, limit = b.BATCHES[batch]
                block = b.sample(exe, seed, start, n, limit)
                b.check_block(block, seed, start, n, limit)
                counts = {}
                steps = 0
                for trial in range(start, start + n):
                    x = b.original.differences(5)
                    cost = 0
                    for depth, gate in enumerate(
                        b.gates_for(seed, trial, limit, limit or 20000), 1
                    ):
                        b.original.apply(x, gate, flip=0)
                        cost += gate[0] == "BXOR"
                        if b.original.correctable(x):
                            counts.setdefault((depth, cost), [0, trial])[0] += 1
                            break
                    else:
                        self.assertNotEqual(limit, 0)
                    steps += depth
                self.assertEqual(block["steps"], steps)
                self.assertEqual(
                    block["histogram"], [[*key, *counts[key]] for key in sorted(counts)]
                )
                if limit:
                    self.assertEqual(len(counts), 1)

    def test_archive(self):
        main, short = b.evaluate(json.loads((b.HERE / "blocks.json").read_text()))
        for result, best, hits, steps, matches, at_most, checks in (
            (main, (14, 6, 110034), 2**18, 277240293, 0, 0, 1),
            (short, (9, 6, 657845777), 9006, 34359729677, 60, 90, 72),
        ):
            self.assertEqual(result["operations_first"], best)
            self.assertEqual(result["bxor_first"], best)
            self.assertEqual((result["hits"], result["steps"]), (hits, steps))
            self.assertEqual(
                (result["match_paper"], result["no_worse"]), (matches, at_most)
            )
            reps = result["verified_block_representatives"]
            self.assertEqual(len(reps), checks)
            for row in reps:
                self.assertEqual(row["table1"], 16)
                self.assertLessEqual(
                    max(row["max_leakage"], row["max_residual"]), 1e-12
                )
                self.assertIn(row["eq73"], (6, 10))
        same = [
            r for r in short["verified_block_representatives"] if r["operations"] == 11
        ]
        self.assertEqual((len(same), min(r["trial"] for r in same)), (42, 47447465))

    def test_reject_corruption(self):
        data = json.loads((b.HERE / "blocks.json").read_text())
        with self.assertRaises(ValueError):
            b.evaluate(data[:-1])
        for block, key in [
            (0, "seed"),
            (0, "cpp_sha256"),
            (64, "histogram_sha256"),
            (64, "steps"),
            (64, "best"),
        ]:
            bad = data.copy()
            bad[block] = dict(data[block], **{key: 0})
            with self.assertRaises(ValueError):
                b.evaluate(bad)

    def test_wrong_first_hit_and_cost(self):
        for d, c in [(10, 6), (12, 6), (11, 7)]:
            with self.assertRaises(ValueError):
                b.verify(2026121802, 16, d, c, 47447465)


if __name__ == "__main__":
    unittest.main()
