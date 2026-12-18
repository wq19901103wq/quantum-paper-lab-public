import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_direct as direct


class BDSWDirectTests(unittest.TestCase):
    def test_exact_four_branch_trace_and_fidelity(self):
        point = direct.simulate_point(Fraction(1, 2))
        expected = {
            "00": Fraction(3, 8),
            "01": Fraction(1, 4),
            "10": Fraction(1, 4),
            "11": Fraction(1, 8),
        }
        for label, probability in expected.items():
            with self.subTest(branch=label):
                record = point["raw"][label]
                self.assertEqual(Fraction(record["probability_exact"]), probability)
                self.assertEqual(
                    sum(
                        Fraction(x)
                        for x in [record["unnormalized_source"][i][i] for i in range(4)]
                    ),
                    probability,
                )
        self.assertEqual(
            point["raw"]["11"]["conditional_source"],
            [
                ["0/1", "0/1", "0/1", "0/1"],
                ["0/1", "1/2", "1/2", "0/1"],
                ["0/1", "1/2", "1/2", "0/1"],
                ["0/1", "0/1", "0/1", "0/1"],
            ],
        )
        self.assertEqual(point["raw"]["11"]["psi_plus_fidelity"], 1.0)

    def test_p_grid_yield_and_zero_probability_not_normalized(self):
        for i in range(17):
            p = Fraction(i, 16)
            point = direct.simulate_point(p)
            self.assertEqual(Fraction(point["raw_11_yield_per_input_pair"]), p * p / 4)
            if p == 0:
                self.assertIsNone(point["raw"]["01"]["conditional_source"])
                self.assertIsNone(point["raw"]["01"]["psi_plus_fidelity"])
            elif p < 1:
                self.assertIsNotNone(point["raw"]["01"]["conditional_source"])
        main = direct.simulate_point(Fraction(1, 2))
        self.assertEqual(Fraction(main["raw_11_yield_per_input_pair"]), Fraction(1, 16))

    def test_all_probabilities_and_entanglement(self):
        for i in range(17):
            p = Fraction(i, 16)
            r = direct.simulate_point(p)
            self.assertEqual(r["input_entangled"], bool(i))
            self.assertEqual(Fraction(r["pt_minor_exact"]), -p * p / 4)
            self.assertEqual(Fraction(r["input_f_exact"]), max(p, (1 - p) / 2))
            self.assertEqual(r["yield_difference"], "0/1")
            t = p * (1 - p)
            b = Fraction(1, 2) - t
            for key, expected in [
                ("raw", [(1 - p) ** 2 + p * p / 2, t, t, p * p / 2]),
                ("bell_diagonalized", [b, t, t, b]),
            ]:
                self.assertEqual(
                    [Fraction(r[key][j]["probability_exact"]) for j in direct.OUTCOMES],
                    expected,
                )
            m = r["raw"]["11"]["unnormalized_source"]
            self.assertEqual(
                [[Fraction(v) for v in row] for row in m],
                [
                    [p * p / 4 if x in (1, 2) and y in (1, 2) else 0 for x in range(4)]
                    for y in range(4)
                ],
            )
            self.assertEqual(
                Fraction(r["bell_diagonalized"]["11"]["psi_plus_fidelity_exact"]),
                p * p / (2 * b),
            )
            if not p:
                self.assertIsNone(r["raw"]["11"]["conditional_source"])
        self.assertEqual(direct.simulate_point(Fraction(1, 2))["lower_bound_ebits"], 0)
        self.assertEqual(direct.simulate_point(Fraction(1))["lower_bound_ebits"], 1)

    def test_continuous_11(self):
        row = direct.coefficients(lambda x: x)["11"]
        self.assertEqual(row["probability"], ["0/1", "0/1", "1/2"])
        for i, line in enumerate(row["source"]):
            for j, v in enumerate(line):
                self.assertEqual(
                    v, ["0/1", "0/1", "1/4" if i in (1, 2) and j in (1, 2) else "0/1"]
                )

    def test_bell_diagonal_comparison_differs(self):
        point = direct.simulate_point(Fraction(1, 2))
        self.assertEqual(
            Fraction(point["bell_diagonalized"]["11"]["probability_exact"]),
            Fraction(1, 4),
        )
        self.assertEqual(point["bell_diagonalized"]["11"]["psi_plus_fidelity"], 0.5)
        self.assertEqual(
            Fraction(point["bell_diagonalized_acceptance_per_input_pair"]),
            Fraction(1, 8),
        )

    def test_cli_writes_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "bdsw-direct" / "metrics.json"
            script = Path(__file__).resolve().parents[1] / "scripts" / "bdsw_direct.py"
            subprocess.run(
                [sys.executable, "-B", str(script), "--output", str(target)],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(len(data["points"]), 17)
            csv_data = target.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", csv_data)
            rows = list(csv.reader(csv_data.decode("utf-8").splitlines()))
            self.assertEqual(len(rows), 69)
            self.assertEqual(rows[0][0], "p")


if __name__ == "__main__":
    unittest.main()
