"""Offline independent entry, coherent-code, and regression checks."""

import importlib.util
import math
from pathlib import Path
import unittest

P = Path(__file__).resolve().parents[1] / "scripts" / "mek_identities.py"
spec = importlib.util.spec_from_file_location("mek_identities", P)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Identities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = m.build()
        cls.rows = {r["name"]: r for r in cls.result["rows"]}

    def test_gate_conventions(self):
        # Top wire is MSB; control=1 flips target with the correct Y phase.
        cy = m.circuit(2, [[("Y", 1, 0)]])
        self.assertEqual(cy[3][2], 1j)
        self.assertEqual(cy[2][3], -1j)
        self.assertEqual(cy[0][0], 1)
        cz = m.circuit(2, [[("Z", 1, 0)]])
        self.assertEqual([cz[i][i] for i in range(4)], [1, 1, 1, -1])
        with self.assertRaises(ValueError):
            m.circuit(2, [[("H", 0), ("X", 1, 0)]])

    def test_every_unitary(self):
        for n, circuits in ((4, m.A), (5, m.B)):
            for columns in circuits:
                u = m.circuit(n, columns)
                self.assertLessEqual(
                    m.compare(m.multiply(m.dagger(u), u), m.identity(1 << n))[
                        "max_error"
                    ],
                    m.TOL,
                )

    def test_paper_claims_preserve_printed_failure(self):
        failures = {
            "8b_unitary_2=3",
            "8b_unitary_3=4",
            "8b_X+1_2=3",
            "8b_X+1_3=4",
            "8b_X-1_2=3",
            "8b_X-1_3=4",
        }
        for r in self.result["rows"]:
            if r["expected_equal"]:
                self.assertEqual(r["equal"], r["name"] not in failures, r["name"])
            else:
                self.assertFalse(r["equal_up_to_global_phase"], r["name"])

    def test_logical_coherence(self):
        # Independently specified stabilized codewords in |00>,|01>,|10>,|11> order.
        v = [[0j] * 4 for _ in range(16)]
        for j, word in enumerate((0, 6, 12, 10)):
            v[word][j] = m.R
            v[word ^ 15][j] = m.R
        self.assertLessEqual(m.compare(v, m.code_basis())["max_error"], m.TOL)
        for columns in m.A:
            u = m.circuit(4, columns)
            # all coherent columns, not just probabilities
            desired = [
                [
                    sum(
                        v[r][k] * m.G["H"][k % 2][j % 2]
                        for k in range(4)
                        if k // 2 == j // 2
                    )
                    for j in range(4)
                ]
                for r in range(16)
            ]
            self.assertLessEqual(
                m.compare(m.multiply(u, v), desired)["max_error"], m.TOL
            )

    def test_kraus_direct_state_contraction(self):
        u = m.circuit(5, m.B[0])
        for sign in (1, -1):
            k = m.kraus(u, sign)
            for j in range(16):
                inp = [0j] * 32
                inp[j] = inp[j + 16] = m.R
                out = [sum(x * y for x, y in zip(r, inp)) for r in u]
                for i in range(16):
                    self.assertAlmostEqual(
                        k[i][j], m.R * (out[i] + sign * out[i + 16]), places=14
                    )

    def test_postselection(self):
        case = self.result["encoded_00"]
        for p, f, ref in zip(
            case["p_plus"], case["plus_fidelity_to_b2"], (1, 1, 0.25, 1, 1), strict=True
        ):
            self.assertAlmostEqual(p, 0.5)
            self.assertAlmostEqual(f, ref)

    def test_phase_and_negative_control(self):
        r = m.compare([[1, 0], [0, -1]], m.identity(2))
        self.assertTrue(r["relative_phase_only"])
        self.assertFalse(r["equal_up_to_global_phase"])
        r = m.compare([[1j, 0], [0, 1j]], m.identity(2))
        self.assertTrue(r["nontrivial_global_phase"])
        self.assertTrue(self.rows["negative_swap_without_CZ"]["relative_phase_only"])
        self.assertAlmostEqual(self.rows["8b_unitary_2=3"]["max_error"], math.sqrt(2))
        for sign in (1, -1):
            self.assertAlmostEqual(self.rows[f"8b_X{sign:+}_2=3"]["max_error"], m.R)


if __name__ == "__main__":
    unittest.main()
