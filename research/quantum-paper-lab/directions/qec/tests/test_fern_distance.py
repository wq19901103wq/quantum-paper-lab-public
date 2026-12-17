import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fern_distance as fd


class FernDistanceTests(unittest.TestCase):
    def test_five_qubit_code_checks_and_decoder_cover_all_syndromes(self):
        checks = fd.make_checks(fd.GENERATORS)
        for i, (x, z) in enumerate(checks):
            for gx, gz in checks[:i]:
                self.assertEqual(fd.symplectic(x, z, gx, gz), 0)
        for logical in fd.CONCAT_LOGICAL_CHECKS:
            for check in (
                *[c for block in fd.INNER_CHECKS for c in block],
                *fd.OUTER_CHECKS,
            ):
                self.assertEqual(fd.symplectic(*logical, *check), 0)
        self.assertEqual(len(fd.INNER_DECODER), 16)
        self.assertEqual(len(fd.OUTER_DECODER), 16)
        self.assertEqual(fd.independent_count(4), 1024650)

    def test_direct_lifted_outer_syndrome_matches_inner_logical_residual(self):
        examples = (
            (0, 0),
            *[
                fd.bits_for("".join(word))
                for word in itertools.islice(itertools.product("IXYZ", repeat=5), 1, 35)
            ],
        )
        for x, z in examples:
            logical_x = logical_z = 0
            for block in range(5):
                mask = 31 << (5 * block)
                residual_x = x & mask
                residual_z = z & mask
                syn = fd.syndrome(
                    residual_x >> (5 * block),
                    residual_z >> (5 * block),
                    fd.make_checks(fd.GENERATORS),
                )
                rx, rz = fd.INNER_DECODER[syn]
                cls = fd.class_of(
                    (residual_x >> (5 * block)) ^ rx,
                    (residual_z >> (5 * block)) ^ rz,
                    fd.LOGICAL_CHECKS,
                )
                logical_x |= cls[1] << block
                logical_z |= cls[0] << block
            residual_x = residual_z = 0
            for block in range(5):
                mask = 31 << (5 * block)
                bx, bz = x & mask, z & mask
                syn = fd.syndrome(bx >> (5 * block), bz >> (5 * block), fd.LOCAL_CHECKS)
                rx, rz = fd.INNER_DECODER[syn]
                residual_x |= bx ^ (rx << (5 * block))
                residual_z |= bz ^ (rz << (5 * block))
            lifted = fd.syndrome(residual_x, residual_z, fd.OUTER_CHECKS)
            effective = fd.syndrome(logical_x, logical_z, fd.make_checks(fd.GENERATORS))
            self.assertEqual(lifted, effective)

    def test_weight_zero_and_single_errors_are_correctable(self):
        self.assertEqual(fd.fixed_decode(0, 0)[2], (0, 0))
        for x, z in fd.pauli_errors(1):
            self.assertEqual(fd.fixed_decode(x, z)[2], (0, 0))

    def test_tables_and_cross_weight_conflicts(self):
        rows = fd.calculate()
        self.assertEqual([r["fixed_decoder_failures"] for r in rows[:4]], [0] * 4)
        # Two errors in each of two blocks, otherwise at most one failed block.
        self.assertEqual(rows[4]["fixed_decoder_failures"], 10 * (10 * 3**2) ** 2)
        self.assertEqual(sum(r["joint_syndrome_conflicts"] for r in rows), 0)
        self.assertEqual(sum(r["total_errors"] for r in rows), 1089526)

    def test_lookup_on_mixed_errors(self):
        tables, failures = fd.lookup_tables()
        checks = (
            tuple(g for block in fd.INNER_CHECKS for g in block)
            + fd.OUTER_CHECKS
            + fd.CONCAT_LOGICAL_CHECKS
        )
        for w in (
            "XXIIIXXIII",
            "IXYZI" * 5,
            "I" * 21 + "XYZZ",
            "XXZZX" * 3 + "I" * 9 + "Y",
        ):
            x, z = fd.bits_for(w)
            raw = logical = 0
            for b, table in enumerate(tables):
                i, j = fd.bits_for(w[5 * b : 5 * b + 5])
                a, v = table[i | (j << 5)]
                raw ^= a
                logical ^= v
            self.assertEqual(raw, fd.syndrome(x, z, checks))
            self.assertEqual(failures[logical], fd.fixed_decode(x, z)[-1] != (0, 0))


if __name__ == "__main__":
    unittest.main()
