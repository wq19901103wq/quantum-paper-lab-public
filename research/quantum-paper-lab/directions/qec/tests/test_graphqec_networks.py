"""Tests for the complete fixed-budget Table 1 neural comparison."""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_networks as g


class Networks(unittest.TestCase):
    def test_table(self):
        result = g.analyze()
        rows = result["comparison"]
        self.assertEqual(result["new_shots"], 440000)
        self.assertEqual(result["total_shots"], 1400000)
        self.assertEqual(len(rows), 15)
        self.assertEqual(len(set((r["method"], r["d"]) for r in rows)), 15)
        neural = [r for r in rows if r["method"] == "GraphQEC"]
        self.assertEqual(
            [r["author_errors"] for r in neural], [5738, 5401, 7426, 8113, 7798]
        )
        self.assertEqual([r["errors"] for r in neural[:2]], [5914, 5319])
        self.assertFalse(result["training"])
        for r in rows:
            self.assertAlmostEqual(r["vs_print"], r["local"] - r["print_value"])
            self.assertEqual(r["within"], abs(r["z"]) <= 3)

    def test_contiguous(self):
        record = json.loads((g.HERE / "nn7.json").read_text())
        self.assertEqual(g.check(7, record)["shots"], 120000)
        for key, value in (("index", 1), ("errors", -1), ("predictions_sha256", "")):
            bad = copy.deepcopy(record)
            bad["blocks"][0][key] = value
            with self.assertRaises(ValueError):
                g.check(7, bad)
        record["blocks"].pop()
        with self.assertRaises(ValueError):
            g.check(7, record)

    def test_resume_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)

            def put(i, index, digest):
                row = dict(
                    meta={"input_sha256": digest},
                    index=index,
                    errors=2,
                    predictions_sha256="e" * 64,
                )
                (cache / f"nn9-{i}.json").write_text(json.dumps(row))

            put(1, 1, "a" * 64)
            put(0, 0, "b" * 64)
            with self.assertRaisesRegex(ValueError, "metadata"):
                g.aggregate(cache, 9)
            put(0, 1, "a" * 64)
            with self.assertRaisesRegex(ValueError, "wrong index"):
                g.aggregate(cache, 9)
            put(0, 0, "a" * 64)
            (cache / "nn9-2.partial").write_text("{")
            records = g.aggregate(cache, 9)
            self.assertEqual([r["index"] for r in records["blocks"]], [0, 1])

    def test_reject_mixed_artifacts(self):
        record = json.loads((g.HERE / "nn11.json").read_text())
        for key in (
            "seed",
            "detectors",
            "parameters",
            "config",
            "checkpoint",
            "upstream",
            "environment",
            "implementation",
        ):
            bad = copy.deepcopy(record)
            bad["meta"][key] = None
            with self.subTest(key=key), self.assertRaises(ValueError):
                g.check(11, bad)
