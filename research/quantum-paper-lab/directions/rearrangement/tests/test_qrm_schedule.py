import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/"scripts"/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


q = load("qrm_schedule")


class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = q.compute()

    def test_transcription_and_reflections(self):
        board = q.parse(q.INITIAL, 8)
        parts = q.split(board)
        self.assertEqual(self.data["split_mismatch"], 0)
        self.assertEqual(self.data["flip_mismatch"], 0)
        self.assertEqual(q.restore(tuple(q.reflect(p, i) for i, p in enumerate(parts))), board)
        for row in self.data["frames"].values():
            self.assertEqual(row["cells"], 64)
        for i in range(4):
            for bit in range(16):
                p = tuple(int(j == bit) for j in range(16))
                self.assertEqual(q.reflect(q.reflect(p, i), i), p)

    def test_fixed_sweep_against_existing_integer_model(self):
        ref = load("qrm_reachable")
        _, actions = ref.model()
        # Exhaust all 4x4 states, including empty/full/boundary cases.
        for s in range(65536):
            bits = tuple((s >> i) & 1 for i in range(16))
            result = q.sweep(bits)
            expected = ref.sweep(s, actions)
            self.assertEqual(sum(v << i for i, v in enumerate(result)), expected)
            self.assertEqual(sum(result), s.bit_count())

    def test_line_translations_and_conservation(self):
        p = q.parse("1100/0010/0000/0001")
        self.assertIsNone(q.line_stage(p, "H", (-1, 0, 0, 0)))
        moved = q.line_stage(p, "H", (1, -1, 0, 0))
        self.assertEqual(moved, q.parse("0110/0100/0000/0001"))
        for raw in q.RAW.values():
            for text in raw.split():
                state = q.parse(text)
                for axis in ("H", "V"):
                    for result in q.successors(state, axis):
                        self.assertEqual(sum(state), sum(result))
        self.assertEqual(q.explain(p, moved)["H"]["minimum_mismatch"], 0)

    def test_two_steps_and_conservation_bounds(self):
        self.assertEqual(self.data["initial_total"], 35)
        self.assertEqual([self.data["frames"][k]["counts"] for k in
                          ("Split", "Flip", "Move1", "Move2")],
                         [[10, 8, 9, 8], [10, 8, 9, 8], [11, 8, 9, 8], [11, 8, 9, 8]])
        self.assertEqual([s["mismatch"] for s in self.data["policies"]["HV"]], [13, 13])
        self.assertEqual([s["center_filled"] for s in self.data["policies"]["HV"]], [15, 16])
        for steps in self.data["policies"].values():
            self.assertEqual(len(steps), 2)
            for step in steps:
                self.assertEqual(step["counts"], self.data["frames"]["Flip"]["counts"])
                self.assertEqual(sum(q.parse(step["restored_board"], 8)), self.data["initial_total"])
        for row in self.data["transitions"].values():
            if row["line_models"] is not None:
                lower = row["conservation_mismatch_lower_bound"]
                for order in ("H", "V", "HV", "VH"):
                    self.assertGreaterEqual(sum(x[order]["minimum_mismatch"]
                                                for x in row["line_models"].values()), lower)

    def test_output_is_deterministic_and_scoped(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/"metrics.json"
            q.write_outputs(output, self.data)
            first = output.read_bytes()
            table = output.with_name("comparison.csv").read_bytes()
            q.write_outputs(output, q.compute())
            self.assertEqual(first, output.read_bytes())
            self.assertEqual(table, output.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first+table)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first), self.data)
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()),
                             ["comparison.csv", "metrics.json"])
            with output.with_name("comparison.csv").open(encoding="utf-8", newline="") as f:
                self.assertGreater(len(list(csv.reader(f))), 10)

    def test_invalid_transcription(self):
        for text in ("1111", "1111/1111/1111/111x", "111/111/111/111"):
            with self.assertRaises(ValueError):
                q.parse(text)


if __name__ == "__main__":
    unittest.main()
