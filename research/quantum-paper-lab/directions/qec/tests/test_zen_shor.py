import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_shor as z

SHOR0, SHORP = (6, 0), (11, 1)


class StimComparison(unittest.TestCase):
    def test_stim_axis_counts(self):
        try:
            import stim
        except ImportError:
            self.skipTest("Optional independent comparison requires Stim")
        from zen_table1 import evaluate_axis
        cases = json.loads(z.REFERENCE.read_bytes())["files"]
        ref = json.loads(z.TABLE1.read_bytes())
        for item in cases:
            result = z.process_file(item, ref)
            ops = []
            for gate in stim.Circuit(item["stim"]):
                ids = gate.targets_copy()
                count = 2 if gate.name in ("CX", "CZ") else 1
                for i in range(0, len(ids), count):
                    step = stim.Circuit()
                    step.append(gate.name, ids[i:i+count])
                    ops.append(step)
            for axis in ("Z", "X"):
                check = evaluate_axis(ops, ref["code_generators"]["Shor"], "0", axis, True)
                for key, value in result["eval_"+axis.lower()].items():
                    if key != "accepted":
                        self.assertEqual(value, check[key], (item["path"], axis, key))


class Pauli(unittest.TestCase):
    def test_ops(self):
        x, zz = z.Pauli(2, x=1), z.Pauli(2, z=1)
        self.assertFalse(x.commutes(zz))
        y = x.mul(zz)
        self.assertEqual((y.get_axis(0), y.ph), (2, 0))  # X*Z = -iY (bits Y, phase 0)
        self.assertEqual(z.Pauli(1, z=1).mul(z.Pauli(1, x=1)).ph, 2)  # Z*X = iY
        self.assertEqual(x.copy().after([("H", (0,))]).get_axis(0), 3)
        self.assertEqual(x.copy().after([("S", (0,))]).get_axis(0), 2)
        p = z.Pauli(2, x=1).after([("CX", (0, 1))])
        self.assertEqual((p.get_axis(0), p.get_axis(1)), (1, 1))

    def test_expectation_zero(self):
        s = z.State.zero(2)
        self.assertEqual(z.expectation(s, z.Pauli(2, z=1)), 1)
        self.assertEqual(z.expectation(s, z.Pauli(2, x=1)), 0)
        self.assertEqual(z.expectation(s, z.Pauli(2, z=3)), 1)


def load_table1():
    return json.loads(z.TABLE1.read_bytes())


def appendix_ops(t1, figure):
    ops = []
    for gate in t1["circuits"][str(figure)].split("; "):
        ops.extend(z.parse_circuit(gate))
    return ops


class Appendix(unittest.TestCase):
    """Cross-check against the numbers already in ZEN_TABLE1_COMPARISON."""

    @classmethod
    def setUpClass(cls):
        t1 = load_table1()
        cls.cw = t1["code_generators"]["Shor"]
        cls.c9 = appendix_ops(t1, 9)  # appendix Shor 0 (LSP+VCS == IFT-LSP)
        cls.c10, cls.c11 = appendix_ops(t1, 10), appendix_ops(t1, 11)  # Shor +

    def _ax(self, ops, axis):
        return z.evaluate_axis(ops, self.cw, axis, len(self.cw[0]), css=True)

    def test_knows_section_iv(self):
        e9z, e9x = self._ax(self.c9, "Z"), self._ax(self.c9, "X")
        self.assertEqual(e9z["silent_harmful"], 42)
        self.assertFalse(e9z["accepted"])
        self.assertTrue(e9x["accepted"])
        self.assertEqual(self._ax(self.c10, "X")["silent_harmful"], 20)
        self.assertEqual(self._ax(self.c11, "X")["silent_harmful"], 22)
        self.assertTrue(self._ax(self.c10, "Z")["accepted"])
        self.assertTrue(self._ax(self.c11, "Z")["accepted"])


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inputs = json.loads(z.REFERENCE.read_bytes())
        cls.rows = [z.process_file(it, load_table1()) for it in inputs["files"]]

    def test_groups_and_labels(self):
        self.assertEqual(len(self.rows), 18)
        self.assertEqual(len([r for r in self.rows if r["group"] == "fully-connected"]), 8)
        self.assertEqual(len([r for r in self.rows if r["group"] == "combined"]), 10)
        self.assertTrue(all(r["label"] is None for r in self.rows if r["group"] == "combined"))
        self.assertEqual({r["stem"] for r in self.rows if r["label"] == "plus-logical"},
                         {"9_0", "9_1", "9_2", "9_6"})
        self.assertEqual({r["stem"] for r in self.rows if r["label"] == "zero-logical"},
                         {"9_0", "9_1", "9_4", "9_6"})

    def test_resources_match_table_i(self):
        for r in self.rows:
            expected = SHORP if r["label"] == "plus-logical" else SHOR0 if r["label"] == "zero-logical" else SHORP
            self.assertEqual(tuple(r["resources"]), expected)
        self.assertTrue(all(r["resource_delta"] == [0, 0]
                            for r in self.rows if r["label"] is not None))

    def test_labels_support_section_iv_axis(self):
        for r in self.rows:
            if r["label"] == "plus-logical":
                self.assertEqual(r["file_name_supports_axis"], "Z")
            elif r["label"] == "zero-logical":
                self.assertEqual(r["file_name_supports_axis"], "X")
            else:
                self.assertIsNone(r["file_name_supports_axis"])
        # Ideal logical expectations match the labelled axis.
        self.assertTrue(all(r["z_logical_expectation"] == 1 and r["x_logical_expectation"] == 0
                            for r in self.rows if r["label"] == "plus-logical"))
        self.assertTrue(all(r["x_logical_expectation"] == 1 and r["z_logical_expectation"] == 0
                            for r in self.rows if r["label"] == "zero-logical"))

    def test_correct_axis_silent_zero(self):
        for r in self.rows:
            correct = r["eval_x"] if r["label"] == "zero-logical" else r["eval_z"]
            self.assertTrue(correct["accepted"], r["stem"])
            self.assertEqual(correct["silent_harmful"], 0, r["stem"])
            self.assertTrue(all(s == 1 for s in correct["target_expectations"]))
            self.assertTrue(all(abs(f) == 1 for f in correct["flag_z_expectations"]))


class Cli(unittest.TestCase):
    def test_writes_metrics_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "new" / "metrics.json"
            subprocess.run([sys.executable, "-B", z.__file__, "--output", str(out)],
                           check=True)
            metrics = json.loads(out.read_text())
            self.assertEqual(metrics["totals"]["author_axis"], "section_iv")
            self.assertEqual(metrics["totals"]["files"], 18)
            data = (out.parent / "comparison.csv").read_bytes()
            self.assertNotIn(b"\r", data)
            with (out.parent / "comparison.csv").open() as fh:
                self.assertEqual(len(list(csv.reader(fh))) - 1, 18)


if __name__ == "__main__":
    unittest.main()
