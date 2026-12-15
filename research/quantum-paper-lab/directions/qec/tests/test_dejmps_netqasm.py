"""Constructed data only; no archived NetQASM execution or network access."""
import copy
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "dejmps_netqasm.py"
spec = importlib.util.spec_from_file_location("dejmps_netqasm", SCRIPT)
netqasm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(netqasm)


def fixture():
    data = []
    for lam, successes in zip(netqasm.LAMBDAS, netqasm.EXPECTED_SUCCESSES):
        f = (1 + 3 * lam) / 4
        _, out = netqasm.theory(f)
        trial = dict(fidelity=out, or_fidelity1=f, or_fidelity2=f)
        data.append(dict(conf=dict(nodes=[dict(gate_fidelity=1, T1=1000),
                                          dict(gate_fidelity=1, T2=2000)],
                                   links=[dict(fidelity=lam)]),
                         success_f=[trial.copy() for _ in range(successes)],
                         failed_f=[trial.copy() for _ in range(100-successes)]))
    return data


class ComparisonTests(unittest.TestCase):
    def test_formula_against_rational_bell_recurrence(self):
        for lam in map(Fraction, ("1", ".9", ".8", ".7", ".6", ".5")):
            a = (1 + 3 * lam) / 4
            b = c = d = (1 - a) / 3
            weights = (a*a+b*b, 2*c*d, c*c+d*d, 2*a*b)
            n = sum(weights)
            p, out = netqasm.theory(float(a))
            self.assertAlmostEqual(p, float(n), places=14)
            self.assertAlmostEqual(out, float(weights[0]/n), places=14)
        self.assertEqual(netqasm.theory(1), (1, 1))
        self.assertEqual(netqasm.theory(.25), (.5, .25))
        self.assertAlmostEqual(netqasm.theory(.625)[1], 13/20)

    def test_all_six_and_wilson(self):
        result = netqasm.compare(fixture())
        for row, count in zip(result["comparison"], netqasm.EXPECTED_SUCCESSES):
            self.assertEqual(row["successes"], count)
            self.assertEqual(row["input_values_checked"], 200)
            self.assertTrue(row["third_party_fidelity_check_passed"])
            self.assertEqual(row["successful_fidelity_valid_count"], count)
        row = result["comparison"][-1]
        self.assertEqual(row["input_fidelity_theory"], .625)
        self.assertEqual(row["success_probability"], .59)
        lo, hi = netqasm.wilson(100, 100)
        self.assertAlmostEqual(lo, .963006501793, places=10)
        self.assertAlmostEqual(hi, 1)
        lo, hi = netqasm.wilson(0, 100)
        self.assertAlmostEqual(lo, 0)
        self.assertAlmostEqual(hi, .036993498207, places=10)
        self.assertEqual(netqasm.wilson(0, 0), (None, None))

    def test_failure_inputs_and_lambda_are_not_fidelity(self):
        data = fixture()
        data[-1]["failed_f"][0]["or_fidelity2"] = .5
        row = netqasm.compare(data)["comparison"][-1]
        self.assertFalse(row["input_fidelity_within_1e3"])
        self.assertAlmostEqual(row["input_max_abs_difference"], .125)
        self.assertEqual(row["input_values_checked"], 200)

    def test_missing_invalid_fields(self):
        data = fixture()
        del data[-1]["success_f"][0]["fidelity"]
        del data[-1]["failed_f"][0]["or_fidelity1"]
        data[-1]["failed_f"][1]["or_fidelity2"] = float("nan")
        row = netqasm.compare(data)["comparison"][-1]
        self.assertIsNone(row["successful_output_fidelity"])
        self.assertEqual(row["successful_fidelity_missing_or_invalid"], 1)
        self.assertEqual(row["input_values_missing_or_invalid"], 2)
        self.assertFalse(row["third_party_fidelity_check_passed"])
        json.dumps(netqasm.compare(data), allow_nan=False)

    def test_tolerance_and_selection(self):
        data = fixture()
        data[-1]["success_f"][0]["fidelity"] += .1
        self.assertFalse(netqasm.compare(data)["comparison"][-1]["output_fidelity_within_1e3"])
        excluded = copy.deepcopy(data[-1])
        excluded["conf"]["nodes"][1]["gate_fidelity"] = .99
        excluded["success_f"] = None
        data.append(excluded)
        self.assertEqual(len(netqasm.compare(data)["comparison"]), 6)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            netqasm.compare(fixture() + [fixture()[0]])
        with self.assertRaisesRegex(ValueError, "missing selected"):
            netqasm.compare(fixture()[:-1])
        data = fixture()
        del data[0]["failed_f"]
        with self.assertRaisesRegex(ValueError, "must be a list"):
            netqasm.compare(data)

    def test_cli_outputs_and_hash(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temporary:
            root = Path(temporary)
            data = fixture()
            # Preserve 216-record shape without selecting extra configurations.
            data.extend([dict(conf=dict(nodes=[])) for _ in range(210)])
            source = root / "input.json"
            source.write_text(json.dumps(data), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--data", str(source),
                 "--outdir", str(root / "out")], check=True, capture_output=True, text=True)
            self.assertFalse(json.loads(completed.stdout)["expected_sha256_matches"])
            metrics = json.loads((root / "out/metrics.json").read_text())
            self.assertTrue(metrics["expected_layout_matches"])
            self.assertEqual(len(metrics["selected_configurations"]), 6)
            with (root / "out/comparison.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[-1]["trials"], "100")


if __name__ == "__main__":
    unittest.main()
