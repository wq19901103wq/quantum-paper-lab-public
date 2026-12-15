"""Independent formula, interval, witness and CLI checks for MEK rounds."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import mek_rounds as m


class RoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = m.build()
        cls.table = m.load()

    def test_original_z_formula_and_two_outputs(self):
        for p in (F(0), F(1, 100), F(1, 10), F(1, 2)):
            z = 1-2*p
            d = 1+2*z**6+z**8
            e, a = m.step("A", p)
            self.assertEqual(a, d/4)
            self.assertEqual(e, F(1, 2)-2*z**5/d)
            eb, ab = m.step("B", p)
            self.assertEqual(ab, (1+15*z**8)/16)
            self.assertEqual(eb, F(1, 2)-(15*z**7+z**15)/(2*(1+15*z**8)))
        convention = self.result["output_convention"]
        self.assertEqual(convention["pair_cost"], 2*convention["per_output_cost"])
        self.assertGreater(convention["either_error"], convention["single_error"])

    def test_printed_intervals_and_power_of_ten_boundary(self):
        self.assertEqual(m.error_bin("1e-8"), (F("9.5e-9"), F("1.5e-8")))
        self.assertEqual(m.error_bin("7e-6"), (F("6.5e-6"), F("7.5e-6")))
        self.assertEqual(self.table["BAA"]["factor"], (F("8.95"), F("9.05")))
        self.assertEqual(self.table["BBA"]["factor"], (F("2.95"), F("3.05")))
        self.assertEqual(m.factor_bin("3.0"), (F("2.95"), F("3.05")))
        self.assertTrue(m.overlap((F(1), F(2)), (F(2), F(3))))

    def test_all_rows_have_one_joint_free_prefix_witness(self):
        states = self.result["free_prefix_witness"]
        pure = {s: (v["error"], v["cost"]) for s, v in self.result["pure_B"].items()}
        self.assertEqual(set(states), set(self.table))
        for seq, state in states.items():
            _, factor = m.baseline(state, pure)
            for axis, value in zip(("error", "cost", "factor"), (*state, factor)):
                self.assertTrue(m.inside(value, self.table[seq][axis]), (seq, axis))
        self.assertTrue(self.result["free_prefix_all_metrics_pass"])
        self.assertEqual(len(self.result["edges"]), 8)
        for edge in self.result["edges"]:
            parent, child = edge["parent"], edge["child"]
            self.assertEqual(m.advance(edge["letter"], states[parent]), states[child])
            self.assertTrue(edge["boxes_overlap"])
        self.assertEqual(states["AAAA"][1], F("696.6"))
        self.assertNotEqual(states["A"], m.schedule("A"))

    def test_fixed_original_condition_still_fails_three_rows(self):
        rows = [r for r in self.result["comparisons"] if r["kind"] == "fixed_p"]
        failed = {r["sequence"] for r in rows if not r["compatible"]}
        self.assertEqual(failed, {"AA", "AAA", "AAAA"})
        self.assertEqual(sum(not r["compatible"] for r in rows), 4)
        for seq in ("B", "BB"):
            self.assertEqual(next(r["value"] for r in rows if
                             r["sequence"] == seq and r["axis"] == "factor"), 1)

    def test_minimal_conflicts_and_deleting_each_constraint(self):
        conflicts = self.result["minimal_conflicts"]
        self.assertEqual(len(conflicts), 5)
        for c in conflicts:
            self.assertGreater(c["gap"], 0)
            self.assertTrue(all(c["deletion_checks"]))
            if len(c["constraints"]) == 2:
                continue  # two disjoint, nonempty intervals
            parent = c["constraints"][0].split(":")[1]
            child = c["constraints"][2].split(":")[1]
            self.assertFalse(m.overlap(c["predicted"], c["observed"]))
            for removed, witness in enumerate(c["deletion_witnesses"]):
                q, e = witness["parent_error"], witness["child_error"]
                if removed != 0:
                    self.assertTrue(m.inside(q, self.table[parent]["error"]))
                if removed != 1:
                    self.assertEqual(m.step(child[-1], q)[0], e)
                if removed != 2:
                    self.assertTrue(m.inside(e, c["observed"]))

    def test_monotone_endpoint_image_contains_intermediate_states(self):
        for edge in self.result["edges"]:
            qlo, qhi = self.table[edge["parent"]]["error"]
            clo, chi = self.table[edge["parent"]]["cost"]
            for weight in (F(0), F(1, 3), F(1)):
                q, cost = qlo+weight*(qhi-qlo), clo+weight*(chi-clo)
                e, c = m.advance(edge["letter"], (q, cost))
                self.assertTrue(m.inside(e, edge["error_image"]))
                self.assertTrue(m.inside(c, edge["cost_image"]))

    def test_archived_figure_checks_and_cropped_errors(self):
        self.assertEqual(self.result["figure6"]["count"], 553)
        self.assertEqual(self.result["figure6"]["passed"], 553)
        self.assertEqual(self.result["figure7"]["calibrated_passed"], 28)
        self.assertEqual(self.result["figure7"]["missing_errors"], ["BBB", "BAAA"])
        rows = [r for r in self.result["comparisons"] if
                r["kind"] == "figure7" and r["axis"] == "error"]
        self.assertEqual({r["sequence"] for r in rows if not r["compatible"]},
                         {"AA", "AAA", "AAAA"})
        self.assertTrue(all(r["linewidth_compatible"] for r in rows))

    def test_cli_reproducible_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            outputs = []
            for name in ("first", "second"):
                path = Path(temp)/name/"metrics.json"
                subprocess.run([sys.executable, "-B", str(SCRIPTS/"mek_rounds.py"),
                                "--output", str(path)], check=True)
                raw = path.read_bytes()
                self.assertNotIn(temp.encode(), raw)
                self.assertNotIn(b"elapsed", raw)
                self.assertNotIn(b"duration", raw)
                x = json.loads(raw)
                data = (path.parent/"comparison.csv").read_bytes()
                self.assertNotIn(b"\r", data)
                with (path.parent/"comparison.csv").open(newline="") as f:
                    self.assertEqual(len(list(csv.DictReader(f))), len(x["comparisons"]))
                outputs.append((raw, data))
            self.assertEqual(outputs[0], outputs[1])


if __name__ == "__main__":
    unittest.main()
