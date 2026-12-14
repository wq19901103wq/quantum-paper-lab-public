# -*- coding: utf-8 -*-
"""Lahiri gross 逻辑基诊断的独立 unittest（纯标准库，Py3.9 兼容）。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lahiri_gross_basis as s

# 与 scripts/lahiri_gross.py 常量逐字一致，检验 ast.literal_eval 读取。
EXPECTED_FLIP = (
    3,
    10,
    17,
    19,
    25,
    28,
    34,
    39,
    43,
    53,
    58,
    67,
    77,
    80,
    82,
    85,
    87,
    96,
    100,
    101,
    104,
    113,
    116,
    118,
    120,
    121,
    132,
    136,
    137,
    143,
)
EXPECTED_BITS = "010010000011"
TARGET = "010101000000"


def pc(value):
    return bin(value).count("1")


class LahiriGrossBasisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.rows = s.evaluate()

    def test_flip_read_via_ast_matches_archived_constant(self):
        flip = s.read_flip_literal()
        self.assertEqual(flip, EXPECTED_FLIP)
        self.assertEqual(len(flip), 30)
        self.assertEqual(len(set(flip)), 30)

    def test_archive_baseline_consistent(self):
        self.assertTrue(self.result["inputs"]["archive_consistent"])
        self.assertEqual(self.result["inputs"]["baseline_bravyi_bits"], EXPECTED_BITS)

    def test_gf2_code_ranks_and_symplectic_dual(self):
        v = self.result["gf2_verification"]
        self.assertEqual(v["rank_x_checks"], 66)
        self.assertEqual(v["rank_z_checks"], 66)
        self.assertTrue(v["x_z_checks_commute"])
        self.assertTrue(v["logical_symplectic_dual"])
        self.assertTrue(v["flip_commutes_z_checks"])
        self.assertEqual(v["flip_syndrome"], EXPECTED_BITS)
        self.assertEqual(pc(s.bitstring_bits(EXPECTED_BITS)), 4)
        self.assertEqual(pc(s.bitstring_bits(TARGET)), 3)

    def test_translation_enumeration_no_exact_solution(self):
        t = self.result["translation_enumeration"]
        self.assertEqual(t["translations_tested"], 72)
        self.assertEqual(t["distinct_bitstrings"], [{"bitstring": EXPECTED_BITS, "count": 72}])
        self.assertEqual(t["exact_matches"], 0)
        self.assertTrue(t["translated_codes_valid"])
        self.assertEqual(t["min_hamming_after_logical_permutation"], 1)
        self.assertEqual(t["raw_hamming_identity"], 5)

    def test_fixed_basis_and_explicit_permutation(self):
        data = self.result["fixed_basis"]
        self.assertEqual(len(data["translations"]), 72)
        self.assertEqual(data["distinct_bitstrings"], 36)
        self.assertEqual(data["exact_matches"], 0)
        self.assertEqual(data["min_distance"], 3)
        self.assertEqual(data["matches_allowing_permutation"], 6)
        example = data["example"]
        order = example["source_index_for_each_target"]
        self.assertEqual(sorted(order), list(range(12)))
        # Independently shift each physical position, keeping the logical basis fixed.
        offset = example["a"], example["b"]
        moved = [
            q // 72 * 72 + 6 * ((q // 6 + offset[0]) % 12) + (q + offset[1]) % 6
            for q in EXPECTED_FLIP
        ]
        lz = s.logical_basis()[1]
        value = "".join(str(sum((z >> q) & 1 for q in moved) % 2) for z in lz)
        self.assertEqual(value, example["bitstring"])
        self.assertEqual("".join(value[i] for i in order), TARGET)

    def test_shortest_cnot_length_and_mapping(self):
        synd = s.bitstring_bits(EXPECTED_BITS)
        tgt = s.bitstring_bits(TARGET)
        gates = s.shortest_cnot(synd, tgt)
        self.assertEqual(len(gates), 5)
        # 与归档报告所列第 4、5、6、11、12 位（1 起始）对应：0 起始 3,4,5,10,11
        self.assertEqual([t for _, t in gates], [3, 4, 5, 10, 11])
        self.assertTrue(all(c == 1 for c, _ in gates))
        m = s.build_matrix(gates)
        self.assertEqual(
            [s.parity(m[j] & synd) for j in range(12)], [(tgt >> j) & 1 for j in range(12)]
        )
        self.assertEqual(s.rank_gf2(m), 12)

    def test_inverse_transpose_reported_and_used(self):
        b = self.result["logical_cnot_basis"]
        self.assertEqual(b["length"], 5)
        self.assertEqual(b["lower_bound"], 5)
        self.assertTrue(b["M_maps_v_to_t"])
        # 独立重算逆转置：M 逆的转置再作用于 X 基。
        synd = s.bitstring_bits(EXPECTED_BITS)
        tgt = s.bitstring_bits(TARGET)
        gates = [(g["control"], g["target"]) for g in b["gates"]]
        m = s.build_matrix(gates)
        m_inv = s.invert_matrix(m, 12)
        m_inv_t = s.transpose_matrix(m_inv, 12)
        self.assertEqual(b["M_inv_T_rows"], s.matrix_rows_dict(m_inv_t))
        # 用逆转置重造 X 基并核验辛对偶。
        xs, zs = s.checks()
        lx, lz = s.logical_basis()
        lz1 = [0] * 12
        for j in range(12):
            for k in range(12):
                if (m[j] >> k) & 1:
                    lz1[j] ^= lz[k]
        lx1 = [0] * 12
        for j in range(12):
            for k in range(12):
                if (m_inv_t[j] >> k) & 1:
                    lx1[j] ^= lx[k]
        self.assertTrue(
            all(
                s.joined_parity(lx1[i], lz1[j]) == (1 if i == j else 0)
                for i in range(12)
                for j in range(12)
            )
        )
        self.assertTrue(all(s.joined_parity(x, z) == 0 for x in lx1 for z in zs))
        self.assertTrue(all(s.joined_parity(z, x) == 0 for z in lz1 for x in xs))
        self.assertEqual(s.syndrome(s.bits(EXPECTED_FLIP), lz1), tgt)

    def test_comparison_rows_cover_both_halves(self):
        metrics = {r["metric"] for r in self.rows}
        self.assertIn("logical_bitstring", metrics)
        self.assertIn("translation_exact_match", metrics)
        self.assertIn("cnot_gates", metrics)
        self.assertIn("flip_reads_as_target", metrics)
        self.assertTrue(all(set(r) == set(self.rows[0]) for r in self.rows))

    def test_diagnostic_not_reproduced_flag(self):
        self.assertFalse(self.result["paper_reproduced"])
        self.assertEqual(self.result["reproduction_status"], "diagnostic-only")
        self.assertFalse(self.result["stim_used"])


if __name__ == "__main__":
    unittest.main()
