"""Standard-library tests; run with -B to avoid workspace bytecode."""
import importlib.util
from pathlib import Path
import struct
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/atommovr_pairs.py"
SPEC = importlib.util.spec_from_file_location("pairs", SCRIPT)
pairs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pairs)


def npy(descr="<i8", shape=(2,), values=(3, 7), order=False, version=1):
    h = repr(dict(descr=descr, shape=shape, fortran_order=order)).encode() + b"\n"
    width = 2 if version == 1 else 4
    payload = struct.pack("<" + str(len(values)) + "q", *values)
    return b"\x93NUMPY" + bytes([version, 0]) + len(h).to_bytes(width, "little") + h + payload


class NpyTests(unittest.TestCase):
    def test_versions(self):
        for version in (1, 2, 3):
            self.assertEqual(pairs.read_npy(npy(version=version)), ((2,), [3, 7]))

    def test_object_and_structured_dtype_rejected(self):
        for dtype in ("|O", [("a", "<i8")]):
            with self.assertRaises(ValueError):
                pairs.read_npy(npy(descr=dtype))

    def test_order_shape_and_truncation_rejected(self):
        for data in (npy(order=True), npy(shape=(-2,)), npy()[:-1], npy()+b"x"):
            with self.assertRaises(ValueError):
                pairs.read_npy(data)

    def test_nonexecuting_header(self):
        h = b"__import__('os').system('false')"
        data = b"\x93NUMPY\x01\x00" + len(h).to_bytes(2, "little") + h
        with self.assertRaises(ValueError):
            pairs.read_npy(data)


class TransitionTests(unittest.TestCase):
    def test_sharp_bounds_exhaustive(self):
        # Enumerate every coupling of binary outcomes for four shots.
        flags = [[bool(mask & (1 << i)) for i in range(4)] for mask in range(16)]
        for s in range(5):
            for t in range(5):
                observed = [pairs.transitions(x, y) for x in flags for y in flags
                            if sum(x) == s and sum(y) == t]
                bound = pairs.transition_bounds(s, t, 4)
                for key in bound:
                    self.assertEqual(bound[key], [min(v[key] for v in observed),
                                                  max(v[key] for v in observed)])

    def test_recovery_breaks_monotonicity(self):
        self.assertEqual(pairs.transitions([True, False], [False, True]),
                         {"recovery": 1, "new_failure": 1})


class ArchiveTests(unittest.TestCase):
    def test_full_budget_and_order(self):
        metric, rows = pairs.analyze()
        self.assertEqual(len(rows), 12)
        self.assertEqual([rows[-1][k] for k in ("vacant_sites", "wrong_species_sites",
                                                 "vacancy_only", "wrong_species_only", "both")],
                         [2481, 2470, 16, 3, 886])
        self.assertEqual(metric["initial_species_min"], [93, 93])
        self.assertEqual([p["successes"] for p in metric["algorithms"][1]["points"]],
                         [999, 998, 876, 628, 328, 95])
        self.assertEqual(metric["algorithms"][1]["same_column_nonmonotone_failure_shots"], 249)
        self.assertTrue(all(p["initial_insufficient_either"] == 0
                            for a in metric["algorithms"] for p in a["points"]))


if __name__ == "__main__":
    unittest.main()
