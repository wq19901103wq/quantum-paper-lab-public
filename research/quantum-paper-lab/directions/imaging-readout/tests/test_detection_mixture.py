"""Geometry edge cases, safe archive parsing, and all 72 replay certificates."""
import importlib.util
import json
from pathlib import Path
import struct
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1]/"scripts/detection_mixture.py"
SPEC = importlib.util.spec_from_file_location("mixture", SCRIPT)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


def array_blob(descr, shape, payload, version=1):
    header = repr(dict(descr=descr, fortran_order=False, shape=shape)).encode("ascii")
    return (b"\x93NUMPY"+bytes((version, 0))+
            struct.pack("<H" if version == 1 else "<I", len(header))+header+payload)


class Geometry(unittest.TestCase):
    def test_hull_discards_interior_and_collinear(self):
        self.assertEqual(m.hull([(0, 0, 0), (0, 1, 1), (1, 1, 2),
                                 (1, 2, 3), (2, 2, 4)]),
                         [(0, 0, 0), (2, 2, 4), (1, 2, 3), (0, 1, 1)])

    def test_rectangle_inside_triangle_needs_mixture(self):
        polygon = [(0, 0, 0), (10, 0, 10), (0, 10, 20)]
        box = (2, 3, 2, 3)
        mix, sep = m.intersection(polygon, box)
        self.assertIsNone(sep)
        x = -sum(p["fp"]*p["weight"] for p in mix)
        y = sum(p["fn"]*p["weight"] for p in mix)
        self.assertTrue(2-1e-12 <= x <= 3+1e-12 and 2-1e-12 <= y <= 3+1e-12)

    def test_joint_infeasible_despite_marginal_overlap(self):
        polygon = [(0, 0, 0), (10, 10, 10)]
        mix, sep = m.intersection(polygon, (0, 2, 8, 10))
        self.assertIsNone(mix)
        self.assertGreater(sep["gap"], 0)

    def test_closed_boundary_and_degenerate_hulls(self):
        for polygon, box in [
                ([(0, 0, 0), (10, 10, 10)], (5, 5, 5, 5)),
                ([(1, 1, 0)], (1, 1, 1, 1))]:
            mix, sep = m.intersection(polygon, box)
            self.assertIsNone(sep)
            self.assertAlmostEqual(sum(p["weight"] for p in mix), 1)

    def test_parser_uint8_ties_versions_and_rejections(self):
        self.assertEqual(m.npy(array_blob("|u1", (2,), b"\x80\x01")), b"\x80\x01")
        self.assertEqual(m.npy(array_blob("<i8", (2,), struct.pack("<qq", 1, 9), 2)), (1, 9))
        for blob in (array_blob("|O", (1,), b"x"),
                     array_blob("|u1", (2,), b"x"),
                     array_blob("|u1", (1, 1), b"x")):
            with self.assertRaises(ValueError):
                m.npy(blob)


class FullReplay(unittest.TestCase):
    def test_all_groups_and_certificates_against_packed_ranks(self):
        old = m.read_csv(m.PREVIOUS/"comparison.csv")
        refs = {(r["method"], r["exposure_ms"], r["kind"]): r
                for r in m.read_csv(m.REFERENCE)}
        totals = [0, 0, 0]
        with zipfile.ZipFile(m.PREVIOUS/"ranks.npz") as z:
            for source in old:
                row = m.analyse(z, source, refs)
                for i, field in enumerate(("old_joint", "deterministic_joint", "mixture_joint")):
                    totals[i] += row[field]
                key = source["variant"]+"_"+source["exposure_ms"]
                bits = m.npy(z.read(key+".npy"))
                ties = set(m.npy(z.read(key+"_ties.npy")))
                certificate = json.loads(row["certificate"])
                mixture, sep = certificate["mixture"], certificate["separation"]
                wanted = {p["cut"]: p for p in mixture} if mixture else {}
                fp, fn = row["empty"], 0
                minimum, maximum = None, None
                for k in range(160001):
                    if k not in ties:
                        if mixture and k in wanted:
                            self.assertEqual((fp, fn), (wanted[k]["fp"], wanted[k]["fn"]))
                        if sep:
                            nx, ny = sep["normal"]
                            value = nx*fp+ny*fn
                            minimum = value if minimum is None else min(minimum, value)
                            maximum = value if maximum is None else max(maximum, value)
                    if k < 160000:
                        y = (bits[k//8] >> (7-k%8)) & 1
                        fp -= 1-y
                        fn += y
                if mixture:
                    self.assertTrue(all(p["cut"] not in ties for p in mixture))
                    self.assertAlmostEqual(sum(p["weight"] for p in mixture), 1)
                    for kind in ("fp", "fn"):
                        count = sum(p[kind]*p["weight"] for p in mixture)
                        self.assertGreaterEqual(count, row[kind+"_count_lower"]-1e-8)
                        self.assertLessEqual(count, row[kind+"_count_upper"]+1e-8)
                else:
                    self.assertEqual([minimum, maximum], sep["hull"])
                    self.assertTrue(maximum < sep["rectangle"][0] or
                                    minimum > sep["rectangle"][1])
                    self.assertGreater(sep["gap"], 0)
        self.assertEqual(totals[:2], [2, 16])
        self.assertGreaterEqual(totals[2], totals[1])


if __name__ == "__main__":
    unittest.main()
