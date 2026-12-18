import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_five_link as m


class FiveLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.evaluate()

    def test_projection(self):
        for op in (*m.OPS.values(), ((1, 2j), (3, -4))):
            for p in m.BELL:
                # Project input and Alice's half on (I x P)|Phi+>, then correct Bob.
                raw = [
                    [sum(op[b][a] * p[a][x] for a in range(2)) / 2 for x in range(2)]
                    for b in range(2)
                ]
                out = [
                    [sum(p[b][y] * raw[b][x] for b in range(2)) for x in range(2)]
                    for y in range(2)
                ]
                self.assertLess(m.dist(out, m.teleported_pauli(op, p)), 1e-12)
        self.assertEqual(
            [r["resource_error"] for r in self.data["physical_outcome_phase_checks"]],
            [0] * 4,
        )

    def test_paths(self):
        self.assertTrue(self.data["passed"])
        for lane in ("fig14", "fig15", "fig16"):
            rs = [r for r in self.data["rows"] if r["lane"] == lane]
            self.assertEqual(len({r["error"] for r in rs}), 16)
            self.assertEqual(len({r["expected_xor"] for r in rs}), 16)
            for r in rs:
                self.assertEqual(r["actual_xor"], [r["expected_xor"]])
                self.assertEqual(r["ancillas"], 16 if lane == "fig15" else 1)
                self.assertLess(r["identity_error"], 1e-12)
            for k, n in [("table1_Fe", 16), ("eq73_Fe", 6), ("unrecovered_Fe", 5)]:
                self.assertEqual(sum(abs(r[k] - 1) < 1e-12 for r in rs), n)

    def test_full_choi(self):
        keys = [
            "fig14",
            "fig15_resource",
            "fig15",
            "fig16_0000",
            "fig16_1000",
            "fig16_average",
        ]
        for name, targets in [
            (
                "coherent_joint",
                [(0.75, 0), (0.75, 0.25), (0.75, 0), (0.5, 0.5), (1, 0), (0.75, 0.25)],
            ),
            (
                "independent_rotations",
                [
                    (0.5, 0),
                    (0.5, -0.25),
                    (0.5, 0),
                    (0.5, -0.25),
                    (0.5, -0.25),
                    (0.5, -0.25),
                ],
            ),
        ]:
            for key, (fe, v) in zip(keys, targets):
                actual = self.data[name][key]["choi"]
                expected = {(0, 0): fe, (1, 1): 1 - fe, (0, 1): 1j * v, (1, 0): -1j * v}
                for i in range(4):
                    for j in range(4):
                        self.assertLess(
                            abs(complex(*actual[i][j]) - expected.get((i, j), 0)),
                            1e-12,
                            (name, key, i, j),
                        )
