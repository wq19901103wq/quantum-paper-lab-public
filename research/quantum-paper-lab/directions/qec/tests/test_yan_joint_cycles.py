import importlib.util
from itertools import product
import json
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/yan_joint_cycles.py"
spec = importlib.util.spec_from_file_location("yan_joint_cycles", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class JointCyclesTests(unittest.TestCase):
    def test_rounding_interval(self):
        self.assertEqual(mod.cycle_sum_range(20), (18, 18))
        self.assertEqual(mod.cycle_sum_range(10), (9, 9))

    def test_bounded_allocation(self):
        # Cross-check the interval DP against every small mask, including the output.
        caps = (2, 3, 2)
        expected = {
            tuple(sum(mod.ceildiv(x * 60000, pe) for x in a) + 1 for pe in mod.PE)
            for a in product(range(3), range(4), range(3))
            if sum(a) == 4
        }
        for targets in product(range(1, 10), repeat=2):
            witness, cycles = mod.allocation_search(caps, 4, 60000, targets, 64)
            feasible = any(
                all(abs(11 * q - 10 * t) <= 5 for q, t in zip(pair, targets))
                for pair in expected
            )
            self.assertEqual(witness is not None, feasible)
            if feasible:
                self.assertIn(cycles, expected)

    def test_archive_rows_are_back_substituted(self):
        root = SCRIPT.parents[1]
        data = json.loads(
            (root / "results/yan-resources-20261215/layers.json").read_text()
        )
        rows = mod.cases(data)
        archived = [x for x in rows if x["variant"] == "archived_real_layer_counts"]
        self.assertEqual([x["d"] for x in archived], [3, 5, 7, 9])
        self.assertEqual([x["positions"] for x in archived], [64, 216, 512, 1000])
        self.assertTrue(all(x["witness"] for x in archived))

    def test_joint_witnesses_and_distance_nine_integer_gap(self):
        root = SCRIPT.parents[1]
        data = json.loads(
            (root / "results/yan-resources-20261215/layers.json").read_text()
        )
        rows = mod.cases(data)
        table6 = [x for x in rows if x["variant"] == "table6_r"]
        self.assertEqual(
            [x["allocation_found"] for x in table6], [True, True, True, False]
        )
        for row, source in zip(table6[:3], data["rows"][:3]):
            allocation = [int(x) for x in row["witness"].split(";")]
            self.assertEqual(sum(allocation), row["retained_target"])
            self.assertTrue(
                all(
                    x <= layer["weights"]
                    for x, layer in zip(allocation, source["layers"])
                )
            )
        inferred = [
            x
            for x in rows
            if x["d"] == 9 and x["variant"] == "print_inferred_integer_positions"
        ]
        self.assertEqual([r["positions"] for r in inferred], [720])
        self.assertEqual(inferred[0]["cycle_vp1902"], 313.5)
        self.assertEqual(
            [
                r["positions"]
                for r in rows
                if r["variant"] == "print_inferred_integer_positions"
            ],
            [48, 178, 179, 180, 448, 720],
        )
        for row in rows:
            if not row["allocation_found"]:
                continue
            source = next(x for x in data["rows"] if x["d"] == row["d"])
            xs = list(map(int, row["witness"].split(";")))
            self.assertEqual(len(xs), 7)
            self.assertEqual(sum(xs), row["retained_target"])
            self.assertTrue(
                all(
                    0 <= x <= layer["weights"] for x, layer in zip(xs, source["layers"])
                )
            )
            for pe, t, field in zip(
                mod.PE, mod.PAPER[row["d"]][-2:], ["cycle_vp1802", "cycle_vp1902"]
            ):
                total = sum(-(-x * row["positions"] // pe) for x in xs) + 1
                self.assertLessEqual(abs(11 * total - 10 * t), 5)
                self.assertAlmostEqual(row[field], 1.1 * total)


if __name__ == "__main__":
    unittest.main()
