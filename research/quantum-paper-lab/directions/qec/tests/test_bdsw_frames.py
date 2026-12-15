"""Exact frame and phase regression tests."""

import csv
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
b = importlib.import_module("bdsw_frames")


class FramesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.rows = b.evaluate()

    def test_external_codewords(self):
        # Cell 5 stores Qiskit indices with q0 at the least significant bit.
        # Project in our convention, where q0 is the leading tensor factor.
        zero = [1] + [0] * 31
        for g in b.EXT:
            zero = [x + y for x, y in zip(zero, b.apply(g, zero))]
        for vector, expected in zip(
            (zero, b.apply("XXXXX", zero)),
            ("+..-.+-..++.-..-.-+.+..--..-.--.", ".--.-..--..+.+-.-..-.++..-+.-..+"),
        ):
            for i, sign in enumerate(expected):
                j = int(format(i, "05b")[::-1], 2)
                self.assertEqual(vector[j], {"+": 1, "-": -1, ".": 0}[sign])

    def test_fixed_signed_mapping(self):
        m = self.m["mapping"]
        self.assertEqual(m["words"], ["H"] * 5)
        self.assertEqual(m["source_to_target"], list(range(5)))
        self.assertEqual(m["output_pauli"], "IIIII")
        self.assertEqual(m["external_generator_target_masks"], [6, 8, 4, 1])
        self.assertEqual(m["candidates_checked"], 1556)
        # H Y H=-Y: preserve signs even when error phases cancel.
        self.assertEqual(b.transform("YIIII", ["H"] * 5, range(5)), (-1, "YIIII"))

    def test_all_errors_and_table(self):
        self.assertTrue(self.m["passed"])
        self.assertEqual(len(self.rows), 1024)
        self.assertEqual(len({r["figure18_error"] for r in self.rows}), 1024)
        self.assertFalse(any(self.m["mismatches"].values()))
        self.assertEqual(len(self.m["table3"]), 16)
        self.assertFalse(any(r["difference"] for r in self.m["table3"]))
        for row in self.rows:
            self.assertEqual(row["mapped_logical"], row["target_logical"])

    def test_exact_basis_phase(self):
        o = self.m["basis_overlap"]
        self.assertEqual(o["common_denominator_squared"], 32768)
        self.assertEqual(
            o["numerators"],
            [[["128", "0"], ["128", "0"]], [["128", "0"], ["-128", "0"]]],
        )
        # Establish exact span and relative phase directly, not only overlaps.
        v = [1] + [0] * 31
        for g in b.EXT:
            v = [a + c for a, c in zip(v, b.apply(g, v))]
        paper = b.r.paper_vectors()
        for j, ext in enumerate((v, b.apply("XXXXX", v))):
            moved, h = b.move(ext, ["H"] * 5, range(5), "IIIII")
            self.assertEqual(h, 5)
            self.assertEqual(moved, [2 * (a + (-1) ** j * c) for a, c in zip(*paper)])
        axes = self.m["mapped_external_logical_axes"]
        self.assertEqual((axes["XXXXX"]["sign"], axes["XXXXX"]["word"]), (1, "ZZZZZ"))
        self.assertEqual((axes["ZZZZZ"]["sign"], axes["ZZZZZ"]["word"]), (1, "XXXXX"))

    def test_original_differences_remain(self):
        self.assertEqual(self.m["original_fixed_basis_amplitude_difference"], "1/4")
        self.assertEqual(self.m["original_projector_difference"], "0")
        self.assertEqual(
            self.m["figure18_paper_overlap"],
            [[["0", "0"], ["1", "0"]], [["1", "0"], ["0", "0"]]],
        )
        self.assertEqual(self.m["author_matrix_fixed_table_single_errors"], 14)
        self.assertEqual(
            [(x["row"], x["column"]) for x in self.m["author_matrix_differences"]],
            [(8, 2), (9, 2)],
        )

    def test_output(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "metrics.json"
            b.run(p)
            first = p.read_bytes()
            csv_first = p.with_name("comparison.csv").read_bytes()
            b.run(p)
            self.assertEqual(first, p.read_bytes())
            self.assertEqual(csv_first, p.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first + csv_first)
            self.assertEqual(json.loads(first), json.loads(json.dumps(self.m)))
            with p.with_name("comparison.csv").open(newline="") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 1024)


if __name__ == "__main__":
    unittest.main()
