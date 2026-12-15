"""MITM 低重枚举全枚举对照、归约判据、fallback 与 gross 回归测试。"""
import csv
import itertools
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lahiri_gross_basis as g
import lahiri_automorphisms as a
import lahiri_incidence as inc
import lahiri_rowspace as rs


def brute_low_weight(rows, n, maxw=6):
    basis = a.row_basis(rows)
    pieces = list(basis.values())
    found = {}
    for msg in range(1 << len(pieces)):
        v = 0
        for j, r in enumerate(pieces):
            if (msg >> j) & 1:
                v ^= r
        w = v.bit_count()
        if 0 < w <= maxw:
            found[v] = w
    return found


def brute_rowspace_group(n, rows):
    rk = g.rank_gf2(rows)
    out = set()
    for p in itertools.permutations(range(n)):
        if g.rank_gf2(list(rows) + [a.permute(r, p) for r in rows]) == rk:
            out.add(p)
    return out


class LowWeightTests(unittest.TestCase):
    def test_mitm_matches_bruteforce(self):
        rng = random.Random(20261215)
        for t in range(10):
            n = rng.randint(6, 13)
            rows = []
            for _ in range(rng.randint(3, min(9, n - 1))):
                w = rng.randint(2, min(5, n))
                mask = 0
                for p in rng.sample(range(n), w):
                    mask |= 1 << p
                rows.append(mask)
            if len(rows) >= 2 and rng.random() < 0.5 and rows[0] != rows[1]:
                rows.append(rows[0] ^ rows[1])
            with self.subTest(t=t, n=n):
                oracle = brute_low_weight(rows, n)
                mitm = rs.low_weight_codewords(rows, n)
                self.assertEqual(set(mitm), set(oracle))
                for m, w in oracle.items():
                    self.assertEqual(mitm[m], w)

    def test_min_weight_equals_generators_implies_equivalence(self):
        for rows, n in [([0b111000, 0b000111], 6),
                        ([0b101010, 0b010101], 6)]:
            with self.subTest(rows=rows, n=n):
                oracle = brute_low_weight(rows, n)
                minw = min(oracle.values())
                minset = {m for m, w in oracle.items() if w == minw}
                self.assertEqual(minset, set(rows))
                for p in itertools.permutations(range(n)):
                    self.assertEqual(
                        rs.row_space_preserved(p, list(rows)),
                        inc.row_sets_preserved(p, list(rows), []))

    def test_fallback_rowspace_group_small(self):
        n = 6
        rows = [0b111000, 0b000111, 0b111111]  # 最小重量集合(2个) != 生成行(3个)
        oracle = brute_low_weight(rows, n)
        minw = min(oracle.values())
        minset = sorted({m for m, w in oracle.items() if w == minw})
        self.assertNotEqual(set(minset), set(rows))
        keep, search = rs.refine_by_low_weight(
            list(rows), [], minset, [], n, 20000)
        self.assertTrue(search["complete"])
        self.assertEqual(set(keep), brute_rowspace_group(n, list(rows)))


class GrossTests(unittest.TestCase):
    def test_gross_reduction_and_output_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "metrics.json"
            rs.main(["--output", str(output)])
            payload = output.read_bytes()
            result = json.loads(payload)
            self.assertNotIn(directory.encode(), payload)
            self.assertNotIn(b"elapsed", payload)
            csv_bytes = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv_bytes)
            self.assertTrue(csv_bytes.endswith(b"\n"))
            self.assertEqual(result["source"], "010010000011")
            self.assertEqual(result["target"], "010101000000")
            x, z = result["low_weight"]["X"], result["low_weight"]["Z"]
            for name in ("X", "Z"):
                row = result["low_weight"][name]
                self.assertEqual(row["min_weight"], 6)
                self.assertEqual(row["weight6_count"], 72)
                self.assertEqual(row["generator_row_count"], 72)
                self.assertTrue(row["minimum_weight_set_equals_generators"])
            self.assertTrue(x["minimum_weight_set_equals_generators"])
            self.assertTrue(z["minimum_weight_set_equals_generators"])
            self.assertTrue(result["reduction_certified"])
            self.assertEqual(result["group"]["order"], 144)
            self.assertTrue(result["group"]["complete"])
            self.assertTrue(result["group"]["all_preserve_rowspaces"])
            self.assertEqual(result["min_hamming"], 3)
            self.assertEqual(result["exact_matches"], 0)
            self.assertFalse(result["target_reachable"])
            self.assertEqual(result["source_orbit_size"], 36)
            self.assertEqual(sum(r["count"] for r in result["readouts"]), 144)
            with output.with_name("comparison.csv").open() as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 5)
            self.assertEqual(rows[0]["delta"], "5")
            self.assertEqual(rows[1]["delta"], "3")


if __name__ == "__main__":
    unittest.main()
