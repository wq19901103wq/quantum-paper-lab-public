"""Exact algebra, physical quotient and impossibility regression tests."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import lahiri_commutant as c
import lahiri_gross_basis as g


class CommutantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, _ = c.evaluate()
        cls.lx, cls.lz = g.logical_basis()
        cls.x, cls.y = [cls.result["translation_rows"][a] for a in ("x", "y")]
        cls.s = g.bitstring_bits(cls.result["source"])
        cls.t = g.bitstring_bits(cls.result["target"])

    def test_fixed_inputs(self):
        self.assertEqual(self.result["flip_weight"], 30)
        self.assertEqual(self.result["source"], "010010000011")
        self.assertEqual(self.result["hamming_distance"], 5)
        self.assertFalse(self.result["paper_reproduced"])

    def test_physical_translations_all_72(self):
        for i in range(12):
            for j in range(6):
                actual = c.translation(i, j, self.lx, self.lz)
                expected = c.multiply(c.power(self.x, i), c.power(self.y, j))
                self.assertEqual(actual, expected)
        self.assertTrue(all(self.result["group_relations"].values()))
        self.assertTrue(
            all(all(v.values()) for v in self.result["physical_checks"].values())
        )

    def test_complete_commutant(self):
        eqs = c.equations(self.x, self.y)
        sol = c.eliminate(eqs, 144)
        self.assertEqual(sol["rank"], 120)
        self.assertEqual(len(sol["nullspace"]), 24)
        self.assertEqual(g.rank_gf2(sol["nullspace"]), 24)
        for flat in sol["nullspace"]:
            m = [(flat >> (12 * i)) & 4095 for i in range(12)]
            for t in (self.x, self.y):
                self.assertEqual(c.multiply(m, t), c.multiply(t, m))
        identity_flat = sum(1 << (13 * i) for i in range(12))
        self.assertTrue(all(not ((identity_flat & e).bit_count() & 1) for e in eqs))

    def test_affine_solutions_are_all_singular(self):
        mapping = self.result["mapping"]
        self.assertTrue(mapping["consistent"])
        self.assertEqual(mapping["coefficient_rank"], 132)
        self.assertEqual(mapping["augmented_rank"], 132)
        self.assertEqual(mapping["affine_dimension"], 12)
        self.assertEqual(
            mapping["solution_rank_histogram"],
            {"4": 16, "6": 288, "8": 1488, "10": 2304},
        )
        self.assertEqual(sum(mapping["solution_rank_histogram"].values()), 4096)
        self.assertFalse(mapping["invertible_mapping_exists"])

    def test_short_kernel_certificate(self):
        w = self.s ^ c.act(self.y, self.s) ^ c.act(c.power(self.y, 2), self.s)
        zero = self.t ^ c.act(self.y, self.t) ^ c.act(c.power(self.y, 2), self.t)
        self.assertEqual(g.bitstring_of(w), "101101000000")
        self.assertEqual(zero, 0)
        modules = self.result["cyclic_modules"]
        self.assertEqual(
            (modules["source_dimension"], modules["target_dimension"]), (6, 4)
        )
        self.assertEqual(
            modules["invertibility_obstruction"]["terms"], [[0, 0], [0, 1], [0, 2]]
        )

    def test_elimination_inconsistent_and_affine(self):
        # x0=0 and x0=1: the returned equation combination must literally be 0=1.
        eqs = [1, 1 | (1 << 2)]
        sol = c.eliminate(eqs, 2)
        self.assertEqual(c.combine(eqs, sol["conflict"]), 1 << 2)
        self.assertIsNone(sol["particular"])
        eqs = [3 | (1 << 2)]
        sol = c.eliminate(eqs, 2)
        generated = {
            sol["particular"] ^ c.combine(sol["nullspace"], i)
            for i in range(1 << len(sol["nullspace"]))
        }
        self.assertEqual(generated, {1, 2})

    def test_old_unconstrained_cnot_is_not_a_commutant(self):
        m = g.build_matrix(g.shortest_cnot(self.s, self.t))
        self.assertEqual(c.act(m, self.s), self.t)
        self.assertEqual(g.rank_gf2(m), 12)
        self.assertTrue(
            any(c.multiply(m, t) != c.multiply(t, m) for t in (self.x, self.y))
        )

    def test_positive_control_dual_and_flip(self):
        # A physical translation itself is an invertible member of the commutant.
        m = self.x
        dual = c.transpose(g.invert_matrix(m, 12))
        new_z = [c.combine(self.lz, row) for row in m]
        new_x = [c.combine(self.lx, row) for row in dual]
        flip = g.bits(g.read_flip_literal())
        self.assertEqual(g.syndrome(flip, new_z), c.act(m, self.s))
        self.assertTrue(
            all(
                g.joined_parity(new_x[i], new_z[j]) == (i == j)
                for i in range(12)
                for j in range(12)
            )
        )

    def test_cli_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "replay/lahiri-commutant/metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(QEC / "scripts/lahiri_commutant.py"),
                    "--output",
                    str(out),
                ],
                check=True,
                capture_output=True,
                cwd=QEC,
            )
            self.assertEqual(json.loads(out.read_text()), self.result)
            self.assertIn(
                "010010000011,5,0", out.with_name("comparison.csv").read_text()
            )


if __name__ == "__main__":
    unittest.main()
