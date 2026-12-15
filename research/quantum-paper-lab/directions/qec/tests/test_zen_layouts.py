import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_layouts as zl

# Resource pair (two-qubit gates, active flags) expected from 20 archived and 2 printed circuits.
EXPECTED = {
    "P4/printed": (14, 1), "P5/printed": (14, 1),
    "15-16/7_3": (13, 1), "2-3/7_2": (14, 2), "2-9/7_3": (14, 1),
    "8-14/7_3": (11, 1), "9-14/7_2": (14, 1), "9-14/7_5": (12, 1),
    "9-14/7_6": (16, 2), "9-14/7_8": (17, 2),
    "1/7_5": (26, 2), "1/7_6": (25, 2), "2/7_0": (22, 2), "2/7_8": (22, 2),
    "2/7_9": (27, 2), "3/7_7": (27, 2), "4/7_1": (29, 3), "4/7_7": (28, 3),
    "5/7_1": (22, 2), "5/7_5": (22, 2), "5/7_8": (24, 2), "5/7_9": (22, 2),
}
# Archived grid cases: (layout_dir, reproducing file stem) for each printed pair.
GRID_TARGET_FILES = {
    "8-14": "7_3", "9-14": "7_5", "15-16": "7_3", "2-9": "7_3", "2-3": "7_2"}
GEOMETRY_REPRODUCED = ("8-14", "9-14", "15-16")   # ①②③ exact cells

IBM_FIRST = {"1": "7_5", "2": "7_0", "3": "7_7", "4": "7_1", "5": "7_1"}


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = zl.build()
        cls.files = {r["layout_dir"] + "/" + r["file"]: r for r in cls.m["files"]}

    def test_input_groups(self):
        self.assertEqual(len(self.files), 22)
        self.assertEqual(self.m["totals"]["grid"], 10)
        self.assertEqual(self.m["totals"]["ibm"], 12)
        self.assertEqual({f["layout_dir"] for f in self.m["files"] if f["group"] == "grid"},
                         {"P4", "P5", "15-16", "2-3", "2-9", "8-14", "9-14"})
        self.assertEqual({f["layout_dir"] for f in self.m["files"] if f["group"] == "ibm"},
                         {"1", "2", "3", "4", "5"})

    def test_resources_match_expected(self):
        for key, pair in EXPECTED.items():
            self.assertEqual((self.files[key]["two_qubit_gates"],
                              self.files[key]["active_flags"]), pair, key)

    def test_all_ideal_and_fault_safe(self):
        for r in self.m["files"]:
            self.assertTrue(r["ideal_ok"], r["path"])
            self.assertTrue(r["accepted_z"], r["path"])
            self.assertEqual(r["silent_harmful_z"], 0, r["path"])

    def test_figure_deltas_zero(self):
        grid = {l["key"]: l for l in self.m["layouts"] if l["group"] == "grid"}
        self.assertEqual({k: tuple(l["target"]) for k, l in grid.items() if l["target"]}, zl.GRID_TARGETS)
        for name in ("2-3", "2-9"):
            self.assertIsNone(grid.pop(name)["target"])
        for l in grid.values():
            self.assertEqual(l["delta"], [0, 0], l["key"])
        ibm = [l for l in self.m["layouts"] if l["group"] == "ibm" and l["target"] is not None]
        self.assertEqual([l["min_res"] for l in ibm], [[22, 2], [27, 2], [28, 3]])
        for l in ibm:
            self.assertEqual(l["delta"], [0, 0])
        self.assertEqual(self.m["totals"]["matched"], 8)  # 5 grid + 3 IBM

    def test_grid_three_by_three_edges(self):
        for r in self.m["files"]:
            if r["group"] == "grid":
                self.assertTrue(r["edge_3x3_ok"], r["path"])

    def test_figure_geometry_rows(self):
        for d, stem in GRID_TARGET_FILES.items():
            r = self.files[d + "/" + stem]
            if d in GEOMETRY_REPRODUCED:
                self.assertIs(r["fig_geom_ok"], True, d)
            else:
                self.assertIs(r["fig_geom_ok"], False, d)

    def test_printed_placements(self):
        for key, flag in [("P4", "9"), ("P5", "14")]:
            row = self.files[key + "/printed"]
            self.assertTrue(row["fig_geom_ok"])
            self.assertEqual(row["flag_physical"], flag)
        for row in self.m["files"]:
            self.assertEqual(row["edges_ok"], row["layout_dir"] != "1")

    def test_stim_crosscheck(self):
        try:
            import stim
        except ImportError:
            self.skipTest("Optional independent comparison requires Stim")
        from zen_table1 import evaluate_axis
        _, _, table, _, cases = zl.load_inputs()
        programs = [item["text"] for item in cases] + [v[1] for v in zl.APPENDIX.values()]
        for row, program in zip(self.m["files"], programs, strict=True):
            ops = []
            for gate in stim.Circuit(program):
                size = 2 if gate.name in ("CX", "CZ") else 1
                ids = gate.targets_copy()
                for i in range(0, len(ids), size):
                    step = stim.Circuit()
                    step.append(gate.name, ids[i:i+size])
                    ops.append(step)
            result = evaluate_axis(ops, table["code_generators"]["Steane"], "0", "Z", True)
            self.assertEqual(result["target_expectations"], [1]*7)
            self.assertEqual(result["silent_harmful"], row["silent_harmful_z"])
            for key in ("faults", "flagged"):
                self.assertEqual(result[key], row[key])

    def test_ibm_physical_numbering(self):
        for d in ("2", "3", "4", "5"):
            self.assertTrue(self.files[d + "/" + IBM_FIRST[d]]["phys_ok"], d)
        r1 = self.files["1/7_5"]
        self.assertFalse(r1["phys_ok"])
        # Directory 1's placement table contains labels 16 and 18, above the
        # 0..15 range used by every other Guadalupe directory.
        _, _, _, places, _ = zl.load_inputs()
        pl = places["1"]
        self.assertTrue(any(p > zl.IBM_MAX_QUBIT for p in pl))
        self.assertIn(18, pl)

    def test_duplicate_ibm_layouts(self):
        min_by_dir = {r["layout_dir"]: r["layout_min"] for r in self.m["files"]
                      if r["group"] == "ibm"}
        self.assertEqual(min_by_dir["2"], min_by_dir["5"])     # same layout
        self.assertNotEqual(min_by_dir["2"], min_by_dir["3"])
        key_count = len({str(l["key"]) for l in self.m["layouts"] if l["group"] == "ibm"})
        self.assertEqual(key_count, 4)                          # 3 figure + 1 invalid


class Cli(unittest.TestCase):
    def test_writes_metrics_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "new" / "metrics.json"
            subprocess.run([sys.executable, "-B", zl.__file__, "--output", str(out)],
                           check=True)
            metrics = json.loads(out.read_text())
            self.assertEqual(metrics["totals"]["files"], 22)
            self.assertEqual(metrics["totals"]["matched"], 8)
            data = (out.parent / "comparison.csv").read_bytes()
            self.assertNotIn(b"\r", data)
            with (out.parent / "comparison.csv").open() as fh:
                self.assertEqual(len(list(csv.reader(fh))) - 1, 22)


if __name__ == "__main__":
    unittest.main()
