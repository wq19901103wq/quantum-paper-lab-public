import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import zhang_transfer as transfer


class TransferTest(unittest.TestCase):
    def test_passive_loss(self):
        for value in (0.4, 1, 5):
            seen = transfer.transfer(value, .943)
            self.assertAlmostEqual(transfer.transfer(seen, 1 / .943), value)
        self.assertAlmostEqual(transfer.port_audit()["passive_loss_residual"], 0.)

    def test_vacuum_and_legacy_reference(self):
        self.assertEqual(transfer.at_port((1, 1), transfer.VICTOR, 1),
                         transfer.at_port((1, 1), transfer.BOB, 2))
        summary = transfer.metrics(transfer.compare(transfer.load()))["summary"]
        for branch in transfer.SOURCES:
            self.assertEqual(summary[f"effective-theory/Victor/{branch}"]["passed"], 7)
        for port, vis, counts in (("Bob", ".972", (1, 1)), ("Victor", ".972", (7, 1)),
                                  ("Bob", ".990", (7, 1)), ("Victor", ".990", (2, 7))):
            self.assertEqual(tuple(summary[f"common-{vis}/{port}/{branch}"]["passed"]
                                   for branch in transfer.SOURCES), counts)

    def test_measurements_do_not_feed_triangle(self):
        data = transfer.load()
        before = transfer.compare(data)
        data[10, "observed_s"] = [(x, 0.) for x, _ in data[10, "observed_s"]]
        after = transfer.compare(data)
        self.assertNotEqual(before, after)
        self.assertEqual([r for r in before if r["branch"] != "square"],
                         [r for r in after if r["branch"] != "square"])

    def test_journal_markers_and_forward_independence(self):
        readings = transfer.final_print(transfer.compare(transfer.load()))
        self.assertEqual(len(readings), 12)
        for r in readings:
            for key in ("v1_minus_print", "model_minus_print"):
                self.assertLess(abs(r[key]), transfer.TOL)
        data = transfer.zhang_loss.load()
        forward = list(transfer.forward_triangles(data))
        self.assertEqual(forward, list(transfer.forward_triangles(
            {key: values for key, values in data.items() if key[0] != 10})))
        self.assertEqual(sum(r["passed"] for r in forward), 8)
        self.assertTrue(all(round(r["power_mw"]) == 0 for r in forward if r["passed"]))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "nested" / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPTS / "zhang_transfer.py"),
                            "--output", str(output)], check=True)
            result = json.loads(output.read_text())
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 202)
            forward = [r for r in rows if r["reading"].startswith("forward-")]
            self.assertEqual(len(forward), 56)
            self.assertEqual({round(float(r["power_mw"])) for r in forward if not r["model"]}, {7, 12})
            self.assertEqual(sum(not r["model"] for r in forward), 16)
            self.assertEqual(sum(group["total"] for group in result["summary"].values()), len(rows))
            self.assertFalse(result["paper_reproduced"])
